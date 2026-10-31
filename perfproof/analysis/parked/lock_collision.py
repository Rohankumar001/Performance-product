import json
import frappe
from perfproof.tracer.drain import parse_callsite


def analyze(run: str) -> list[dict]:
    """Lock Collision Map: flags tables and callsites with > 5000 ms lock wait or deadlocks."""
    findings = []
    events = frappe.db.sql(
        """
        SELECT table_name, index_name, lock_mode, is_deadlock,
               SUM(wait_ms) as total_wait_ms, MAX(wait_ms) as max_wait_ms,
               COUNT(*) as event_count,
               waiting_callsite, blocking_callsite
        FROM `tabPerfProof Lock Event`
        WHERE run = %s
        GROUP BY table_name, waiting_callsite, blocking_callsite, is_deadlock
        HAVING total_wait_ms > 5000 OR is_deadlock = 1
        ORDER BY total_wait_ms DESC
        """,
        (run,),
        as_dict=True,
    )

    for ev in events:
        is_deadlock = bool(ev.is_deadlock)
        severity = "Critical" if (is_deadlock or ev.total_wait_ms > 15000) else "High"
        file_path, line_no = parse_callsite(ev.waiting_callsite)

        title = f"Deadlock on {ev.table_name}" if is_deadlock else f"Severe lock contention on `{ev.table_name}` ({round(ev.total_wait_ms/1000, 1)}s total wait)"

        findings.append({
            "title": title,
            "run": run,
            "insight": "Lock Collision",
            "severity": severity,
            "status": "Open",
            "app": "frappe" if ev.table_name.startswith("tabSeries") else "erpnext",
            "ref_doctype": ev.table_name.replace("tab", ""),
            "impact_ms_at_peak": round(ev.max_wait_ms, 2),
            "file_path": file_path or (ev.waiting_callsite or "unknown"),
            "line_no": line_no or 1,
            "evidence_json": json.dumps({
                "table_name": ev.table_name,
                "total_wait_ms": round(ev.total_wait_ms, 2),
                "max_wait_ms": round(ev.max_wait_ms, 2),
                "event_count": ev.event_count,
                "waiting_callsite": ev.waiting_callsite,
                "blocking_callsite": ev.blocking_callsite,
                "is_deadlock": is_deadlock,
                "recommendation": "Shorten database transactions, avoid manual frappe.db.commit() during doc events, and reorder table locks consistently.",
            }),
        })

    return findings

