import json
import frappe
from perfproof.tracer.drain import parse_callsite


def analyze(run: str) -> list[dict]:
    """Hook Cost Map: flags doc_event hooks adding > 150 ms p95 at peak stage."""
    findings = []
    # Query hook stats for the highest stage
    stats = frappe.db.sql(
        """
        SELECT ref_doctype, event, handler, app, `count`, total_ms, p95_ms, stage_no
        FROM `tabPerfProof Hook Stat`
        WHERE run = %s
        ORDER BY p95_ms DESC
        """,
        (run,),
        as_dict=True,
    )

    for s in stats:
        if s.p95_ms > 150.0:
            severity = "Critical" if s.p95_ms > 500.0 else "High"
            file_path, line_no = parse_callsite(s.handler)
            findings.append({
                "title": f"Slow hook `{s.handler}` on {s.ref_doctype} ({s.event})",
                "run": run,
                "insight": "Hook Cost",
                "severity": severity,
                "status": "Open",
                "app": s.app or "custom",
                "ref_doctype": s.ref_doctype,
                "impact_ms_at_peak": round(s.p95_ms, 2),
                "file_path": file_path or s.handler,
                "line_no": line_no or 1,
                "evidence_json": json.dumps({
                    "event": s.event,
                    "handler": s.handler,
                    "call_count": s.count,
                    "total_ms": round(s.total_ms, 2),
                    "p95_ms": round(s.p95_ms, 2),
                    "stage_no": s.stage_no,
                    "recommendation": "Optimize database queries inside hook or convert synchronous logic to frappe.enqueue.",
                }),
            })

    return findings

