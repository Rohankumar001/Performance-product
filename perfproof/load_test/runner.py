"""Apache JMeter-compatible load testing runner engine for Frappe and ERPNext."""

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
import psutil
import requests
import frappe
from frappe import _


class LoadTestExecutionManager:
    """Manages concurrent JMeter-style load test execution, live telemetry, and aggregate reports."""

    def __init__(self, plan_data: Dict[str, Any]):
        self.plan_data = plan_data
        self.title = plan_data.get("title", "ERPNext Load Test")
        self.thread_group = plan_data.get("thread_group", {})
        self.samplers = plan_data.get("samplers", [])
        self.connection_name = plan_data.get("connection_name") or "Local Bench (pp.localhost)"

        # Thread Group Parameters
        self.virtual_users = int(self.thread_group.get("virtual_users", 10))
        self.ramp_up_sec = float(self.thread_group.get("ramp_up_sec", 5.0))
        self.duration_sec = float(self.thread_group.get("duration_sec", 30.0))
        self.iterations = int(self.thread_group.get("iterations", 2))
        self.think_time_sec = float(self.thread_group.get("think_time_sec", 1.0))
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

    def _run_virtual_user(self, vu_id: int, conn_info: Dict[str, Any]):
        """Executes test iterations for a single virtual user."""
        # Calculate ramp-up staggered delay
        if self.virtual_users > 1 and self.ramp_up_sec > 0:
            delay = (vu_id - 1) * (self.ramp_up_sec / float(self.virtual_users))
            time.sleep(delay)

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

        try:
            for iteration in range(1, self.iterations + 1):
                if self.is_stopped:
                    break
                if (time.time() - self.start_time) > self.duration_sec:
                    break

                for sampler in self.samplers:
                    if self.is_stopped:
                        break

                    self._execute_sampler(sampler, session, headers, conn_info["site_url"], variables_context, vu_id)

                    # JMeter Think Time / Timer
                    if self.think_time_sec > 0:
                        time.sleep(self.think_time_sec)
        except Exception as e:
            frappe.logger("perfproof").error(f"Error in virtual user {vu_id}: {e}")
        finally:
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
        raw_endpoint = sampler.get("endpoint", "")
        raw_payload = sampler.get("payload", "{}")
        expected_status = int(sampler.get("expected_status", 200))
        max_latency_ms = float(sampler.get("max_latency_ms", 5000))
        extract_var = sampler.get("extract_variable", "")
        var_name = sampler.get("variable_name", "")

        # Variable substitution: {{var_name}}
        endpoint = self._interpolate(raw_endpoint, ctx)
        payload_str = self._interpolate(raw_payload, ctx)
        url = f"{base_url}{endpoint}" if endpoint.startswith("/") else endpoint

        # Custom headers
        req_headers = dict(base_headers)
        if sampler.get("headers"):
            try:
                custom_h = json.loads(sampler["headers"])
                req_headers.update(custom_h)
            except Exception:
                pass

        t0 = time.time()
        success = False
        status_code = 0
        response_text = ""
        error_msg = ""
        bytes_received = 0

        try:
            if method == "POST":
                try:
                    json_data = json.loads(payload_str)
                    if isinstance(json_data, dict) and "Sales Order" in url:
                        if not json_data.get("items"):
                            json_data["items"] = [{"item_code": "PERF-ITEM-01", "qty": 1, "rate": 100.0}]
                        if not json_data.get("delivery_date"):
                            json_data["delivery_date"] = (datetime.now() + timedelta(days=7)).strftime("%Y-%m-%d")
                    res = session.post(url, json=json_data, headers=req_headers, timeout=15)
                except json.JSONDecodeError:
                    res = session.post(url, data=payload_str, headers=req_headers, timeout=15)
            elif method == "PUT":
                try:
                    json_data = json.loads(payload_str)
                    res = session.put(url, json=json_data, headers=req_headers, timeout=15)
                except json.JSONDecodeError:
                    res = session.put(url, data=payload_str, headers=req_headers, timeout=15)
            elif method == "DELETE":
                res = session.delete(url, headers=req_headers, timeout=15)
            else:
                res = session.get(url, headers=req_headers, timeout=15)

            latency_ms = (time.time() - t0) * 1000.0
            status_code = res.status_code
            response_text = res.text[:2000]  # Store preview
            bytes_received = len(res.content)

            # Assertions
            if status_code == expected_status:
                if latency_ms <= max_latency_ms:
                    success = True
                else:
                    error_msg = f"Response time {round(latency_ms, 1)}ms exceeded threshold ({max_latency_ms}ms)"
            else:
                error_msg = f"HTTP status {status_code} != expected {expected_status}"

            # Variable Extractor (JSON Path)
            if success and extract_var and var_name:
                try:
                    res_json = res.json()
                    val = self._extract_json_path(res_json, extract_var)
                    if val is not None:
                        ctx[var_name] = val
                except Exception:
                    pass

        except Exception as e:
            latency_ms = (time.time() - t0) * 1000.0
            error_msg = str(e)
            success = False

        sample_record = {
            "sampler_name": name,
            "method": method,
            "url": url,
            "status_code": status_code,
            "latency_ms": round(latency_ms, 2),
            "success": success,
            "error_msg": error_msg,
            "bytes_received": bytes_received,
            "vu_id": vu_id,
            "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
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
        """Extract value using dot notation, e.g. data.name or message.name."""
        parts = path.split(".")
        cur = data
        for p in parts:
            if isinstance(cur, dict) and p in cur:
                cur = cur[p]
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

    def _update_cache(self, status: str = "Running"):
        """Save telemetry to Frappe cache for live polling."""
        report = self.generate_aggregate_report()
        elapsed = time.time() - (self.start_time or time.time())
        throughput = len(self.samples) / max(elapsed, 0.1)

        payload = {
            "run_id": self.run_id,
            "title": self.title,
            "status": status,
            "elapsed_sec": round(elapsed, 1),
            "total_samples": len(self.samples),
            "active_vus": self.active_vus,
            "max_vus": self.virtual_users,
            "throughput_rps": round(throughput, 1),
            "aggregate_report": report["aggregate_table"],
            "totals": report["totals"],
            "view_results_tree": self.samples[-30:],  # Last 30 requests for Results Tree
            "resources": self.live_telemetry,
        }

        frappe.cache().set_value(f"perfproof_load_test_{self.run_id}", json.dumps(payload), expires_in_sec=3600)

    def generate_aggregate_report(self) -> Dict[str, Any]:
        """Calculates standard Apache JMeter Aggregate Report metrics."""
        with self._lock:
            all_samples = list(self.samples)

        elapsed = time.time() - (self.start_time or time.time())
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for s in all_samples:
            grouped.setdefault(s["sampler_name"], []).append(s)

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
            avg = sum(lats) / count if count else 0
            median = lats[int(count * 0.50)] if count else 0
            p90 = lats[int(count * 0.90)] if count else 0
            p95 = lats[int(count * 0.95)] if count else 0
            p99 = lats[int(count * 0.99)] if count else 0
            min_lat = lats[0] if count else 0
            max_lat = lats[-1] if count else 0
            err_pct = (errors / float(count)) * 100.0 if count else 0.0
            t_put = count / max(elapsed, 0.1)
            kb_sec = (bytes_sum / 1024.0) / max(elapsed, 0.1)

            aggregate_table.append({
                "label": label,
                "samples": count,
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
        tot_avg = sum(all_latencies) / tot_count if tot_count else 0
        tot_median = all_latencies[int(tot_count * 0.50)] if tot_count else 0
        tot_p90 = all_latencies[int(tot_count * 0.90)] if tot_count else 0
        tot_p95 = all_latencies[int(tot_count * 0.95)] if tot_count else 0
        tot_p99 = all_latencies[int(tot_count * 0.99)] if tot_count else 0
        tot_min = all_latencies[0] if tot_count else 0
        tot_max = all_latencies[-1] if tot_count else 0
        tot_err_pct = (all_errors / float(tot_count)) * 100.0 if tot_count else 0.0
        tot_t_put = tot_count / max(elapsed, 0.1)
        tot_kb_sec = (all_bytes / 1024.0) / max(elapsed, 0.1)

        totals = {
            "label": "Total",
            "samples": tot_count,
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
                    "aggregate_report": report["aggregate_table"],
                    "totals": report["totals"],
                    "resources": self.live_telemetry,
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
                    "errors": int(item["samples"] * (item["error_pct"] / 100.0)),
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
