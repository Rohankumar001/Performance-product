"""Report Export engine for JMeter Load Test results in CSV, JSON, and HTML formats."""

import csv
import io
import json
from typing import Any, Dict
import frappe


class ResultExporter:
    """Generates downloadable benchmark reports in CSV, JSON, and HTML."""

    @staticmethod
    def to_csv(run_data: Dict[str, Any]) -> str:
        """Convert Aggregate Report table into CSV format."""
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        headers = [
            "Label", "Samples", "Average (ms)", "Median (ms)",
            "90% Line (ms)", "95% Line (ms)", "99% Line (ms)",
            "Min (ms)", "Max (ms)", "Error %", "Throughput (req/s)", "KB/sec"
        ]
        writer.writerow(headers)

        # Rows
        aggregate_table = run_data.get("aggregate_report", [])
        for row in aggregate_table:
            writer.writerow([
                row.get("label"), row.get("samples"), row.get("average_ms"), row.get("median_ms"),
                row.get("p90_ms"), row.get("p95_ms"), row.get("p99_ms"),
                row.get("min_ms"), row.get("max_ms"), row.get("error_pct"),
                row.get("throughput_rps"), row.get("received_kb_sec")
            ])

        # Totals
        totals = run_data.get("totals", {})
        if totals:
            writer.writerow([
                "TOTAL", totals.get("samples"), totals.get("average_ms"), totals.get("median_ms"),
                totals.get("p90_ms"), totals.get("p95_ms"), totals.get("p99_ms"),
                totals.get("min_ms"), totals.get("max_ms"), totals.get("error_pct"),
                totals.get("throughput_rps"), totals.get("received_kb_sec")
            ])

        return output.getvalue()

    @staticmethod
    def to_jtl(run_data: Dict[str, Any]) -> str:
        """Convert raw request samples into standard Apache JMeter .jtl CSV format."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([
            "timeStamp", "elapsed", "label", "responseCode", "responseMessage",
            "threadName", "dataType", "success", "failureMessage",
            "bytes", "sentBytes", "grpThreads", "allThreads", "URL", "Latency"
        ])
        max_vus = run_data.get("max_vus", 1)
        for s in run_data.get("view_results_tree", []):
            ts_ms = int(float(s.get("start_ts", 0)) * 1000)
            elapsed_ms = int(round(float(s.get("latency_ms", 0))))
            code = s.get("status_code", 0)
            ok = bool(s.get("success", False))
            req_payload = s.get("request_payload") or s.get("payload") or ""
            writer.writerow([
                ts_ms,
                elapsed_ms,
                s.get("label") or s.get("sampler_name") or "HTTP Request",
                code,
                "OK" if ok else (s.get("error_msg") or "Error"),
                f"Thread Group 1-{s.get('vu_id', 1)}",
                "text",
                "true" if ok else "false",
                "" if ok else (s.get("error_msg") or ""),
                s.get("bytes_received", 0),
                len(str(req_payload).encode("utf-8")),
                s.get("active_vus", 1),
                max_vus,
                s.get("url", ""),
                elapsed_ms,
            ])
        return output.getvalue()

    @staticmethod
    def to_json(run_data: Dict[str, Any]) -> str:
        """Export full telemetry and results tree as formatted JSON."""
        return json.dumps(run_data, indent=2)

    @staticmethod
    def to_html(run_data: Dict[str, Any]) -> str:
        """Generate a standalone printable HTML performance dashboard."""
        run_id = run_data.get("run_id", "RUN-Report")
        title = run_data.get("title", "Performance Test")
        status = run_data.get("status", "Completed")
        totals = run_data.get("totals", {})
        rows = run_data.get("aggregate_report", [])

        table_rows = ""
        for r in rows:
            table_rows += f"""
            <tr>
              <td><strong>{r.get('label')}</strong></td>
              <td>{r.get('samples')}</td>
              <td>{r.get('average_ms')} ms</td>
              <td>{r.get('median_ms')} ms</td>
              <td>{r.get('p90_ms')} ms</td>
              <td style="color: #2563eb; font-weight: 600;">{r.get('p95_ms')} ms</td>
              <td>{r.get('min_ms')} ms</td>
              <td>{r.get('max_ms')} ms</td>
              <td style="color: {'#dc2626' if r.get('error_pct', 0) > 0 else '#059669'};">{r.get('error_pct')}%</td>
              <td><strong>{r.get('throughput_rps')}/s</strong></td>
            </tr>
            """

        html = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>PerfProof AI — JMeter Benchmark Report: {title}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f8fafc; color: #0f172a; padding: 30px; }}
    .report-card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 24px; max-width: 1000px; margin: 0 auto; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }}
    .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #e2e8f0; padding-bottom: 16px; margin-bottom: 20px; }}
    .title {{ font-size: 20px; font-weight: bold; margin: 0; }}
    .meta {{ font-size: 13px; color: #64748b; margin-top: 4px; }}
    .badge {{ background: #ecfdf5; color: #047857; padding: 4px 10px; border-radius: 4px; font-weight: bold; font-size: 12px; }}
    .metrics-grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 24px; }}
    .metric-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 12px; }}
    .metric-title {{ font-size: 11px; font-weight: bold; color: #64748b; text-transform: uppercase; }}
    .metric-val {{ font-size: 22px; font-weight: bold; color: #0f172a; margin-top: 4px; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 10px; }}
    th {{ background: #f1f5f9; padding: 10px; text-align: right; border-bottom: 2px solid #cbd5e1; font-weight: 600; color: #475569; }}
    th:first-child, td:first-child {{ text-align: left; }}
    td {{ padding: 10px; border-bottom: 1px solid #f1f5f9; text-align: right; }}
    tr:hover td {{ background: #f8fafc; }}
    .total-row td {{ background: #f1f5f9; font-weight: bold; border-top: 2px solid #cbd5e1; }}
  </style>
</head>
<body>
  <div class="report-card">
    <div class="header">
      <div>
        <h1 class="title">{title}</h1>
        <div class="meta">Run ID: {run_id} · Target: pp.localhost:8004 · Framework: Frappe v16.54.0</div>
      </div>
      <div>
        <span class="badge">{status}</span>
      </div>
    </div>

    <div class="metrics-grid">
      <div class="metric-box">
        <div class="metric-title">Total Samples</div>
        <div class="metric-val">{totals.get('samples', 0)}</div>
      </div>
      <div class="metric-box">
        <div class="metric-title">Throughput</div>
        <div class="metric-val">{totals.get('throughput_rps', 0)} req/s</div>
      </div>
      <div class="metric-box">
        <div class="metric-title">Average Latency</div>
        <div class="metric-val">{totals.get('average_ms', 0)} ms</div>
      </div>
      <div class="metric-box">
        <div class="metric-title">95th Percentile</div>
        <div class="metric-val">{totals.get('p95_ms', 0)} ms</div>
      </div>
    </div>

    <h3 style="font-size: 15px; margin-bottom: 8px;">Apache JMeter Aggregate Report</h3>
    <table>
      <thead>
        <tr>
          <th>Label</th>
          <th># Samples</th>
          <th>Average</th>
          <th>Median</th>
          <th>90% Line</th>
          <th>95% Line</th>
          <th>Min</th>
          <th>Max</th>
          <th>Error %</th>
          <th>Throughput</th>
        </tr>
      </thead>
      <tbody>
        {table_rows}
        <tr class="total-row">
          <td>TOTAL</td>
          <td>{totals.get('samples', 0)}</td>
          <td>{totals.get('average_ms', 0)} ms</td>
          <td>{totals.get('median_ms', 0)} ms</td>
          <td>{totals.get('p90_ms', 0)} ms</td>
          <td style="color: #2563eb;">{totals.get('p95_ms', 0)} ms</td>
          <td>{totals.get('min_ms', 0)} ms</td>
          <td>{totals.get('max_ms', 0)} ms</td>
          <td>{totals.get('error_pct', 0)}%</td>
          <td><strong>{totals.get('throughput_rps', 0)}/s</strong></td>
        </tr>
      </tbody>
    </table>
  </div>
</body>
</html>
"""
        return html


@frappe.whitelist()
def export_run_csv(run_id: str):
    """Return CSV formatted string of run aggregate report."""
    from perfproof.api.load_test import _load_run_telemetry
    return ResultExporter.to_csv(_load_run_telemetry(run_id))


@frappe.whitelist()
def export_run_html(run_id: str):
    """Return standalone HTML dashboard."""
    from perfproof.api.load_test import _load_run_telemetry
    return ResultExporter.to_html(_load_run_telemetry(run_id))

