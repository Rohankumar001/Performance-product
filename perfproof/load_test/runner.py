"""Apache JMeter-compatible load testing runner engine for Frappe and ERPNext."""

import json
import math
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Dict, List, Optional
import psutil
import requests
import frappe
from frappe import _


def _percentile(sorted_vals: List[float], pct: float) -> float:
    """Calculate percentile using linear interpolation (matching Apache JMeter / R-7)."""
    n = len(sorted_vals)
    if n == 0:
        return 0.0
    if n == 1:
        return sorted_vals[0]
    pos = (n - 1) * pct
    lo = int(pos)
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return sorted_vals[lo] + frac * (sorted_vals[hi] - sorted_vals[lo])


def _redact_headers(headers: Dict[str, str]) -> Dict[str, str]:
    """Mask secret tokens before recording headers for View Results Tree inspection."""
    redacted: Dict[str, str] = {}
    for k, v in headers.items():
        if k.lower() in ("authorization", "cookie", "x-frappe-csrf-token"):
            if isinstance(v, str) and v.lower().startswith("token ") and ":" in v:
                prefix = v.split(":", 1)[0]
                redacted[k] = f"{prefix}:********"
            else:
                redacted[k] = "********"
        else:
            redacted[k] = v
    return redacted


class LoadTestExecutionManager:
    """Manages concurrent JMeter-style load test execution, live telemetry, and aggregate reports."""

    def __init__(self, plan_data: Dict[str, Any]):
        self.plan_data = plan_data
        self.title = plan_data.get("title", "ERPNext Load Test")
        self.thread_group = plan_data.get("thread_group", {})
        self.samplers = plan_data.get("samplers", [])
        self.connection_name = plan_data.get("connection_name") or "Local Bench (pp.localhost)"

        # Thread Group Parameters
        self.virtual_users = max(1, int(self.thread_group.get("virtual_users", 10)))
        self.ramp_up_sec = max(0.0, float(self.thread_group.get("ramp_up_sec", 5.0)))
        self.duration_sec = max(0.0, float(self.thread_group.get("duration_sec", 30.0)))
        self.iterations = int(self.thread_group.get("iterations", 2))
        self.think_time_sec = max(0.0, float(self.thread_group.get("think_time_sec", 1.0)))
        self.concurrency_profile = self.thread_group.get("concurrency_profile", "Stepped")

        # Run State
        self.site = getattr(frappe.local, "site", "pp.localhost")
        self.run_id = f"RUN-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.is_running = False
        self.is_stopped = False
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None

        # Resolve credentials in the caller thread while frappe.local is bound
        self.conn_info = self._resolve_connection()

        # Thread-safe sample collection
        self._lock = threading.Lock()
        self.samples: List[Dict[str, Any]] = []
        self.active_vus = 0
        self.live_telemetry: Dict[str, Any] = {}

    def _resolve_connection(self) -> Dict[str, Any]:
        """Resolve target credentials and base URL."""
        if frappe.db.exists("PerfProof Connection", self.connection_name):
            doc = frappe.get_doc("PerfProof Connection", self.connection_name)
            site_url = doc.site_url or "http://pp.localhost:8004"
            api_key = doc.api_key or ""
            api_secret = doc.get_password("api_secret") or ""
            site_name = doc.site_name or ""
            env = doc.environment_type or "Local"
            confirmed = doc.confirmed_test_site
        else:
            site_url = "http://pp.localhost:8004"
            admin = frappe.get_doc("User", "Administrator")
            api_key = admin.api_key
            api_secret = admin.get_password("api_secret")
            site_name = "pp.localhost"
            env = "Local"
            confirmed = 1

        if env == "Production" and not confirmed:
            raise frappe.ValidationError("Safety Check: Target is marked as Production. Load testing is blocked.")

        return {
            "site_url": site_url.rstrip("/"),
            "api_key": api_key,
            "api_secret": api_secret,
            "site_name": site_name,
        }

    def start_background(self) -> str:
        """Launch load test in a background thread."""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return self.run_id

    def stop(self):
        """Signal running load test to stop."""
        self.is_stopped = True

    def run(self):
        """Execute the load test plan."""
        try:
            frappe.init(site=self.site)
            frappe.connect()
        except Exception:
            pass

        self.is_running = True
        self.start_time = time.time()
        conn_info = self.conn_info

        # Update initial state in cache
        self._update_cache(status="Running")

        # Start background resource sampler
        monitor_thread = threading.Thread(target=self._monitor_resources, daemon=True)
        monitor_thread.start()

        # Launch Virtual Users via ThreadPoolExecutor
        try:
            with ThreadPoolExecutor(max_workers=self.virtual_users) as executor:
                futures = [
                    executor.submit(self._run_virtual_user, vu_id, conn_info)
                    for vu_id in range(1, self.virtual_users + 1)
                ]
                for future in futures:
                    try:
                        future.result()
                    except Exception as e:
                        frappe.logger("perfproof").error(f"Error in virtual user thread: {e}")
        finally:
            self.is_running = False
            self.end_time = time.time()
            self._finalize_run()

    def _vu_start_delay(self, vu_id: int) -> float:
        """Compute VU start delay according to the selected concurrency profile."""
        if self.virtual_users <= 1 or self.ramp_up_sec <= 0:
            return 0.0

        profile = (self.concurrency_profile or "Linear").strip().lower()
        if profile == "constant":
            return 0.0
        if profile == "stepped":
            steps = min(5, max(2, self.virtual_users))
            step_size = math.ceil(self.virtual_users / steps)
            step_idx = (vu_id - 1) // step_size
            return step_idx * (self.ramp_up_sec / float(steps))
        if profile == "spike":
            baseline_vus = max(1, int(math.floor(self.virtual_users * 0.2)))
            if vu_id <= baseline_vus:
                return 0.0
            return self.ramp_up_sec * 0.5
        # Linear (default)
        return (vu_id - 1) * (self.ramp_up_sec / float(self.virtual_users))

    def _run_virtual_user(self, vu_id: int, conn_info: Dict[str, Any]):
        """Executes test iterations for a single virtual user."""
        delay = self._vu_start_delay(vu_id)
        if delay > 0:
            # Sleep in small increments so Stop responds quickly
            wake_at = time.time() + delay
            while time.time() < wake_at and not self.is_stopped:
                time.sleep(min(0.2, max(0.0, wake_at - time.time())))

        if self.is_stopped:
            return

        with self._lock:
            self.active_vus += 1

        session = requests.Session()
        headers = {
            "Authorization": f"token {conn_info['api_key']}:{conn_info['api_secret']}",
            "X-PerfProof-Run": self.run_id,
            "X-PerfProof-VU": str(vu_id),
        }
        if conn_info.get("site_name"):
            headers["Host"] = conn_info["site_name"]

        variables_context: Dict[str, Any] = {
            "vu_id": vu_id,
            "timestamp": int(time.time()),
        }

        # Total window is ramp-up + sustain duration (duration_sec represents time at full load)
        deadline = (self.start_time + self.ramp_up_sec + self.duration_sec) if self.duration_sec > 0 else None
        max_iters = self.iterations if self.iterations > 0 else None

        try:
            iteration = 0
            while not self.is_stopped:
                if max_iters is not None and iteration >= max_iters:
                    break
                if deadline is not None and time.time() >= deadline:
                    break

                iteration += 1
                num_samplers = len(self.samplers)
                is_last_planned_iter = max_iters is not None and iteration >= max_iters

                for s_idx, sampler in enumerate(self.samplers):
                    if self.is_stopped:
                        break
                    if deadline is not None and time.time() >= deadline:
                        break

                    self._execute_sampler(sampler, session, headers, conn_info["site_url"], variables_context, vu_id)

                    is_very_last_step = is_last_planned_iter and (s_idx == num_samplers - 1)
                    if self.think_time_sec > 0 and not is_very_last_step and not self.is_stopped:
                        if deadline is None or time.time() + self.think_time_sec < deadline:
                            time.sleep(self.think_time_sec)
        except Exception as e:
            frappe.logger("perfproof").error(f"Error in virtual user {vu_id}: {e}")
        finally:
            session.close()
            with self._lock:
                self.active_vus = max(0, self.active_vus - 1)

    def _execute_sampler(
        self,
        sampler: Dict[str, Any],
        session: requests.Session,
        base_headers: Dict[str, str],
        base_url: str,
        ctx: Dict[str, Any],
        vu_id: int,
    ):
        """Execute a single HTTP Request Sampler, measure latency, and evaluate assertions."""
        name = sampler.get("name", "HTTP Request")
        method = sampler.get("method", "GET").upper()
        raw_endpoint = sampler.get("endpoint") or sampler.get("path") or ""
        raw_payload = sampler.get("payload", "{}")
        if isinstance(raw_payload, (dict, list)):
            raw_payload = json.dumps(raw_payload)
        expected_status = int(sampler.get("expected_status") or sampler.get("expect") or 200)
        max_latency_ms = float(sampler.get("max_latency_ms", 5000))
        response_contains = (sampler.get("response_contains") or "").strip()

        extract_var = (sampler.get("extract_variable") or "").strip()
        var_name = (sampler.get("variable_name") or "").strip()
        if not extract_var:
            ui_extract = (sampler.get("extract") or "").strip()
            if ui_extract and ui_extract != "—":
                if "→" in ui_extract:
                    left, right = ui_extract.split("→", 1)
                    extract_var, var_name = left.strip(), right.strip()
                elif "->" in ui_extract:
                    left, right = ui_extract.split("->", 1)
                    extract_var, var_name = left.strip(), right.strip()
                else:
                    extract_var = ui_extract

        # Variable substitution: {{var_name}}
        endpoint = self._interpolate(raw_endpoint, ctx)
        payload_str = self._interpolate(raw_payload or "", ctx)
        url = f"{base_url}{endpoint}" if endpoint.startswith("/") else endpoint

        # Custom headers (with variable interpolation)
        req_headers = dict(base_headers)
        raw_headers = sampler.get("headers")
        if raw_headers:
            try:
                if isinstance(raw_headers, dict):
                    custom_h = {k: self._interpolate(str(v), ctx) for k, v in raw_headers.items()}
                else:
                    custom_h = json.loads(self._interpolate(str(raw_headers), ctx))
                if isinstance(custom_h, dict):
                    req_headers.update(custom_h)
            except Exception:
                pass

        t0 = time.time()
        success = False
        status_code = 0
        response_text = ""
        response_headers: Dict[str, str] = {}
        error_msg = ""
        bytes_received = 0
        sent_body_display = ""

        try:
            if method in ("POST", "PUT", "PATCH"):
                sent_body_display = payload_str
                try:
                    json_data = json.loads(payload_str) if payload_str else {}
                    res = session.request(method, url, json=json_data, headers=req_headers, timeout=15)
                except json.JSONDecodeError:
                    res = session.request(method, url, data=payload_str, headers=req_headers, timeout=15)
            elif method == "DELETE":
                res = session.delete(url, headers=req_headers, timeout=15)
            else:
                res = session.get(url, headers=req_headers, timeout=15)

            t1 = time.time()
            latency_ms = (t1 - t0) * 1000.0
            status_code = res.status_code
            response_text = res.text[:8000]
            response_headers = dict(res.headers)
            header_bytes = sum(len(k) + len(v) + 4 for k, v in res.headers.items())
            bytes_received = len(res.content) + header_bytes

            # Assertions
            if status_code != expected_status:
                error_msg = f"HTTP status {status_code} != expected {expected_status}"
            elif latency_ms > max_latency_ms:
                error_msg = f"Response time {round(latency_ms, 1)}ms exceeded threshold ({max_latency_ms}ms)"
            elif response_contains and response_contains not in res.text:
                error_msg = f"Response body missing expected text '{response_contains}'"
            else:
                success = True

            # Variable Extractor (JSON Path supporting dot and [index] notation)
            if success and extract_var and var_name:
                try:
                    res_json = res.json()
                    val = self._extract_json_path(res_json, extract_var)
                    if val is not None:
                        ctx[var_name] = val
                except Exception:
                    pass

        except Exception as e:
            t1 = time.time()
            latency_ms = (t1 - t0) * 1000.0
            error_msg = str(e)
            success = False

        redacted_req_headers = _redact_headers(req_headers)
        sample_record = {
            "label": name,
            "sampler_name": name,
            "method": method,
            "url": url,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 2),
            "success": success,
            "error_msg": error_msg,
            "bytes_received": bytes_received,
            "vu_id": vu_id,
            "active_vus": self.active_vus,
            "start_ts": t0,
            "end_ts": t1,
            "timestamp": datetime.fromtimestamp(t0).strftime("%H:%M:%S.%f")[:-3],
            "request_headers": redacted_req_headers,
            "request_payload": sent_body_display,
            "payload": sent_body_display,
            "response_headers": response_headers,
            "response_body": response_text,
            "response_preview": response_text[:500] if response_text else "",
        }

        with self._lock:
            self.samples.append(sample_record)

    def _interpolate(self, text: str, ctx: Dict[str, Any]) -> str:
        """Replace {{key}} tokens with values from context."""
        if not text:
            return ""

        def repl(match):
            key = match.group(1).strip()
            return str(ctx.get(key, match.group(0)))

        return re.sub(r"\{\{([^}]+)\}\}", repl, text)

    def _extract_json_path(self, data: Any, path: str) -> Any:
        """Extract value using dot/index notation, e.g. data.name, data[0].name, or message.docs[0].name."""
        if not path:
            return None
        tokens = re.findall(r"[^.\[\]]+|\[\d+\]", path)
        cur = data
        for tok in tokens:
            if tok.startswith("[") and tok.endswith("]"):
                idx = int(tok[1:-1])
                if isinstance(cur, list) and 0 <= idx < len(cur):
                    cur = cur[idx]
                else:
                    return None
            elif isinstance(cur, dict) and tok in cur:
                cur = cur[tok]
            elif isinstance(cur, list) and tok.isdigit():
                idx = int(tok)
                if 0 <= idx < len(cur):
                    cur = cur[idx]
                else:
                    return None
            else:
                return None
        return cur

    def _monitor_resources(self):
        """Live monitoring daemon for CPU, RAM, and active connections."""
        try:
            frappe.init(site=self.site)
            frappe.connect()
        except Exception:
            pass

        while self.is_running and not self.is_stopped:
            try:
                cpu = psutil.cpu_percent(interval=None)
                ram = psutil.virtual_memory().percent
                mariadb_threads = 0
                try:
                    proc_list = frappe.db.sql("SELECT count(*) FROM information_schema.processlist")
                    mariadb_threads = proc_list[0][0] if proc_list else 0
                except Exception:
                    pass

                self.live_telemetry = {
                    "cpu_pct": cpu,
                    "ram_pct": ram,
                    "active_db_connections": mariadb_threads,
                }
                self._update_cache(status="Running")
            except Exception:
                pass
            time.sleep(1.0)

    def _build_time_series(self, all_samples: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Bucket samples into time windows for active-users and latency charts."""
        if not all_samples or not self.start_time:
            return []

        end_ts = self.end_time or time.time()
        total_span = max(1.0, end_ts - self.start_time)
        bucket_sec = max(1.0, math.ceil(total_span / 30.0))

        buckets: Dict[int, List[Dict[str, Any]]] = {}
        for s in all_samples:
            ts = s.get("end_ts") or s.get("start_ts") or self.start_time
            idx = max(0, int((ts - self.start_time) // bucket_sec))
            buckets.setdefault(idx, []).append(s)

        series = []
        for idx in sorted(buckets.keys()):
            items = buckets[idx]
            lats = sorted(it["latency_ms"] for it in items)
            errs = sum(1 for it in items if not it.get("success", True))
            vus = max((it.get("active_vus", 1) for it in items), default=0)
            t_offset = idx * bucket_sec
            series.append({
                "t_sec": round(t_offset, 1),
                "label": datetime.fromtimestamp(self.start_time + t_offset).strftime("%H:%M:%S"),
                "active_vus": vus,
                "samples": len(items),
                "p50_ms": round(_percentile(lats, 0.50), 1),
                "p95_ms": round(_percentile(lats, 0.95), 1),
                "throughput_rps": round(len(items) / bucket_sec, 1),
                "error_pct": round((errs / float(len(items))) * 100.0, 2),
            })
        return series

    def _update_cache(self, status: str = "Running"):
        """Save telemetry to Frappe cache for live polling."""
        with self._lock:
            samples_snapshot = list(self.samples)

        report = self.generate_aggregate_report()
        ref_end = self.end_time if self.end_time is not None else time.time()
        elapsed = max(0.0, ref_end - (self.start_time or ref_end))

        payload = {
            "run_id": self.run_id,
            "title": self.title,
            "status": status,
            "elapsed_sec": round(elapsed, 1),
            "total_samples": len(samples_snapshot),
            "active_vus": self.active_vus,
            "max_vus": self.virtual_users,
            "throughput_rps": report["totals"].get("throughput_rps", 0.0),
            "aggregate_report": report["aggregate_table"],
            "totals": report["totals"],
            "view_results_tree": samples_snapshot[-100:],
            "time_series": self._build_time_series(samples_snapshot),
            "run_config": {
                "virtual_users": self.virtual_users,
                "ramp_up_sec": self.ramp_up_sec,
                "duration_sec": self.duration_sec,
                "iterations": self.iterations,
                "think_time_sec": self.think_time_sec,
                "concurrency_profile": self.concurrency_profile,
            },
            "resources": self.live_telemetry,
        }

        frappe.cache().set_value(f"perfproof_load_test_{self.run_id}", json.dumps(payload), expires_in_sec=3600)

    def _span_seconds(self, items: List[Dict[str, Any]], fallback_elapsed: float) -> float:
        """Compute JMeter-style sample window duration (max_end - min_start) with safe minimum."""
        starts = [it["start_ts"] for it in items if "start_ts" in it]
        ends = [it["end_ts"] for it in items if "end_ts" in it]
        if starts and ends:
            span = max(ends) - min(starts)
            if span > 0.001:
                return span
        return max(fallback_elapsed, 0.001)

    def generate_aggregate_report(self) -> Dict[str, Any]:
        """Calculates standard Apache JMeter Aggregate Report metrics."""
        with self._lock:
            all_samples = list(self.samples)

        ref_end = self.end_time if self.end_time is not None else time.time()
        elapsed = max(ref_end - (self.start_time or ref_end), 0.001)
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for s in all_samples:
            label = s.get("label") or s.get("sampler_name") or "HTTP Request"
            grouped.setdefault(label, []).append(s)

        aggregate_table = []
        all_latencies: List[float] = []
        all_errors = 0
        all_bytes = 0

        for label, items in grouped.items():
            lats = [it["latency_ms"] for it in items]
            all_latencies.extend(lats)
            errors = sum(1 for it in items if not it["success"])
            all_errors += errors
            bytes_sum = sum(it.get("bytes_received", 0) for it in items)
            all_bytes += bytes_sum

            lats.sort()
            count = len(lats)
            avg = sum(lats) / count if count else 0.0
            median = _percentile(lats, 0.50)
            p90 = _percentile(lats, 0.90)
            p95 = _percentile(lats, 0.95)
            p99 = _percentile(lats, 0.99)
            min_lat = lats[0] if count else 0.0
            max_lat = lats[-1] if count else 0.0
            err_pct = (errors / float(count)) * 100.0 if count else 0.0
            span_sec = self._span_seconds(items, elapsed)
            t_put = count / span_sec
            kb_sec = (bytes_sum / 1024.0) / span_sec

            aggregate_table.append({
                "label": label,
                "method": items[0].get("method", "GET"),
                "samples": count,
                "errors": errors,
                "average_ms": round(avg, 1),
                "median_ms": round(median, 1),
                "p90_ms": round(p90, 1),
                "p95_ms": round(p95, 1),
                "p99_ms": round(p99, 1),
                "min_ms": round(min_lat, 1),
                "max_ms": round(max_lat, 1),
                "error_pct": round(err_pct, 2),
                "throughput_rps": round(t_put, 1),
                "received_kb_sec": round(kb_sec, 2),
            })

        # Overall Totals row
        all_latencies.sort()
        tot_count = len(all_latencies)
        tot_avg = sum(all_latencies) / tot_count if tot_count else 0.0
        tot_median = _percentile(all_latencies, 0.50)
        tot_p90 = _percentile(all_latencies, 0.90)
        tot_p95 = _percentile(all_latencies, 0.95)
        tot_p99 = _percentile(all_latencies, 0.99)
        tot_min = all_latencies[0] if tot_count else 0.0
        tot_max = all_latencies[-1] if tot_count else 0.0
        tot_err_pct = (all_errors / float(tot_count)) * 100.0 if tot_count else 0.0
        tot_span = self._span_seconds(all_samples, elapsed)
        tot_t_put = tot_count / tot_span if tot_count else 0.0
        tot_kb_sec = (all_bytes / 1024.0) / tot_span if tot_count else 0.0

        totals = {
            "label": "Total",
            "samples": tot_count,
            "errors": all_errors,
            "average_ms": round(tot_avg, 1),
            "median_ms": round(tot_median, 1),
            "p90_ms": round(tot_p90, 1),
            "p95_ms": round(tot_p95, 1),
            "p99_ms": round(tot_p99, 1),
            "min_ms": round(tot_min, 1),
            "max_ms": round(tot_max, 1),
            "error_pct": round(tot_err_pct, 2),
            "throughput_rps": round(tot_t_put, 1),
            "received_kb_sec": round(tot_kb_sec, 2),
        }

        return {"aggregate_table": aggregate_table, "totals": totals}

    def _finalize_run(self):
        """Persist execution results to Frappe Database."""
        try:
            frappe.init(site=self.site)
            frappe.connect()
        except Exception:
            pass

        final_status = "Stopped" if self.is_stopped else "Completed"
        self._update_cache(status=final_status)
        report = self.generate_aggregate_report()
        with self._lock:
            samples_snapshot = list(self.samples)
        time_series = self._build_time_series(samples_snapshot)

        try:
            # Check or create scenario document
            scn_name = None
            scenarios = frappe.get_all("PerfProof Scenario", filters={"title": self.title}, limit=1)
            if scenarios:
                scn_name = scenarios[0].name
            else:
                scn = frappe.get_doc({
                    "doctype": "PerfProof Scenario",
                    "title": self.title,
                    "load_profile": self.concurrency_profile,
                    "steps_users": str(self.virtual_users),
                    "stage_duration_sec": int(self.duration_sec),
                    "validated": 1,
                    "scenario_json": json.dumps(self.plan_data),
                })
                scn.insert(ignore_permissions=True)
                scn_name = scn.name

            # Insert PerfProof Run
            run_doc = frappe.get_doc({
                "doctype": "PerfProof Run",
                "name": self.run_id,
                "scenario": scn_name,
                "status": final_status,
                "environment": self.connection_name,
                "peak_users_reached": self.virtual_users,
                "breaking_point_users": self.virtual_users if report["totals"]["error_pct"] > 5.0 else 0,
                "started_on": datetime.fromtimestamp(self.start_time or time.time()),
                "ended_on": datetime.fromtimestamp(self.end_time or time.time()),
                "summary_json": json.dumps({
                    "run_id": self.run_id,
                    "title": self.title,
                    "status": final_status,
                    "aggregate_report": report["aggregate_table"],
                    "totals": report["totals"],
                    "resources": self.live_telemetry,
                    "time_series": time_series,
                    "run_config": {
                        "virtual_users": self.virtual_users,
                        "ramp_up_sec": self.ramp_up_sec,
                        "duration_sec": self.duration_sec,
                        "iterations": self.iterations,
                        "think_time_sec": self.think_time_sec,
                        "concurrency_profile": self.concurrency_profile,
                    },
                    "view_results_tree": samples_snapshot[-100:],
                }),
            })
            run_doc.insert(ignore_permissions=True)

            # Insert Step Stats for each sampler
            for item in report["aggregate_table"]:
                frappe.get_doc({
                    "doctype": "PerfProof Step Stat",
                    "run": self.run_id,
                    "stage_no": 1,
                    "role_key": "Load User",
                    "step_key": item["label"],
                    "count": item["samples"],
                    "p50_ms": item["median_ms"],
                    "p95_ms": item["p95_ms"],
                    "errors": item.get("errors", 0),
                }).insert(ignore_permissions=True)

            frappe.db.commit()
        except Exception as e:
            frappe.logger("perfproof").error(f"Failed to record load test run in database: {e}")
        finally:
            try:
                if threading.current_thread() is not threading.main_thread():
                    frappe.destroy()
            except Exception:
                pass
