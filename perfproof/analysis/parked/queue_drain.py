import json
import frappe


def analyze(run: str) -> list[dict]:
    """Queue Drain Time: flags background job queues failing to clear within SLA."""
    findings = []

    jobs = frappe.db.sql(
        """
        SELECT queue, method, enqueued, completed, backlog_peak, drain_time_sec, avg_wait_ms
        FROM `tabPerfProof Job Stat`
        WHERE run = %s AND (drain_time_sec > 300 OR backlog_peak > 100)
        """,
        (run,),
        as_dict=True,
    )

    for j in jobs:
        findings.append({
            "title": f"Background queue `{j.queue}` backlog buildup ({j.backlog_peak} jobs, drain {round(j.drain_time_sec/60, 1)} min)",
            "run": run,
            "insight": "Queue Drain",
            "severity": "High" if j.drain_time_sec > 600 else "Medium",
            "status": "Open",
            "app": "frappe",
            "ref_doctype": "RQ Job",
            "impact_ms_at_peak": round(j.avg_wait_ms, 2),
            "file_path": "common_site_config.json",
            "line_no": 1,
            "evidence_json": json.dumps({
                "queue": j.queue,
                "method": j.method,
                "enqueued": j.enqueued,
                "completed": j.completed,
                "backlog_peak": j.backlog_peak,
                "drain_time_sec": j.drain_time_sec,
                "recommendation": "Increase background worker processes or route heavy jobs to a dedicated queue.",
            }),
        })

    return findings

