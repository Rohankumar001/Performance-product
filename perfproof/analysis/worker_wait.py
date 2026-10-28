import json
import frappe


def analyze(run: str) -> list[dict]:
    """Worker Wait vs Work Time: distinguishes worker starvation from slow code."""
    findings = []

    stages = frappe.db.sql(
        """
        SELECT stage_no, users, queue_wait_pct, cpu_app_pct, cpu_db_pct, p95_ms
        FROM `tabPerfProof Run Stage`
        WHERE run = %s
        ORDER BY stage_no DESC
        """,
        (run,),
        as_dict=True,
    )

    for st in stages:
        if st.queue_wait_pct and st.queue_wait_pct > 30.0:
            if st.cpu_app_pct and st.cpu_app_pct < 70.0:
                findings.append({
                    "title": f"Gunicorn Worker Starvation at {st.users} users ({round(st.queue_wait_pct, 1)}% time waiting in backlog)",
                    "run": run,
                    "insight": "Worker Wait",
                    "severity": "High",
                    "status": "Open",
                    "app": "frappe",
                    "ref_doctype": "Server Config",
                    "impact_ms_at_peak": round(st.p95_ms * (st.queue_wait_pct / 100.0), 2),
                    "file_path": "common_site_config.json",
                    "line_no": 1,
                    "evidence_json": json.dumps({
                        "stage_no": st.stage_no,
                        "users": st.users,
                        "queue_wait_pct": round(st.queue_wait_pct, 1),
                        "cpu_app_pct": round(st.cpu_app_pct, 1),
                        "recommendation": "Increase gunicorn_workers in common_site_config.json or supervisor. CPU has headroom.",
                    }),
                })
                break
            else:
                findings.append({
                    "title": f"CPU Saturation at {st.users} users (App CPU {round(st.cpu_app_pct, 1)}%)",
                    "run": run,
                    "insight": "Worker Wait",
                    "severity": "Critical",
                    "status": "Open",
                    "app": "frappe",
                    "ref_doctype": "Server Config",
                    "impact_ms_at_peak": round(st.p95_ms, 2),
                    "file_path": "common_site_config.json",
                    "line_no": 1,
                    "evidence_json": json.dumps({
                        "stage_no": st.stage_no,
                        "users": st.users,
                        "cpu_app_pct": round(st.cpu_app_pct, 1),
                        "recommendation": "Horizontal scaling required: add another app server node behind load balancer.",
                    }),
                })
                break

    return findings

