import json
import frappe


def analyze(run: str) -> list[dict]:
    """Naming Series Pressure: flags contention and serialization bottlenecks on tabSeries."""
    findings = []

    # Check lock events on tabSeries
    locks = frappe.db.sql(
        """
        SELECT SUM(wait_ms) as total_wait_ms, MAX(wait_ms) as max_wait_ms, COUNT(*) as cnt
        FROM `tabPerfProof Lock Event`
        WHERE run = %s AND table_name LIKE '%%tabSeries%%'
        """,
        (run,),
        as_dict=True,
    )

    if locks and locks[0].total_wait_ms and locks[0].total_wait_ms > 2000.0:
        findings.append({
            "title": f"High Naming Series Contention on tabSeries ({round(locks[0].total_wait_ms/1000, 1)}s total lock wait)",
            "run": run,
            "insight": "Naming Series",
            "severity": "High",
            "status": "Open",
            "app": "frappe",
            "ref_doctype": "Series",
            "impact_ms_at_peak": round(locks[0].max_wait_ms, 2),
            "file_path": "frappe/model/naming.py",
            "line_no": 1,
            "evidence_json": json.dumps({
                "total_wait_ms": round(locks[0].total_wait_ms, 2),
                "max_wait_ms": round(locks[0].max_wait_ms, 2),
                "lock_events_count": locks[0].cnt,
                "recommendation": "Configure series partitioning or consider auto-increment primary keys / UUIDs for ultra-high transaction volume DocTypes.",
            }),
        })

    return findings

