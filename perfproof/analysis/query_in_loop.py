import json
import frappe


def analyze(run: str) -> list[dict]:
    """Query in Loop: detects queries repeated N >= 5 times from identical callsite."""
    findings = []

    rows = frappe.db.sql(
        """
        SELECT fingerprint_hash, app, callsite_file, callsite_line,
               count, total_ms, p95_ms, normalized_sql
        FROM `tabPerfProof Query Stat`
        WHERE run = %s AND count >= 5
        ORDER BY count DESC, total_ms DESC
        LIMIT 30
        """,
        (run,),
        as_dict=True,
    )

    for r in rows:
        severity = "Critical" if r.count >= 20 else "High"
        findings.append({
            "title": f"Query in loop: {r.count} executions from {r.callsite_file}:{r.callsite_line}",
            "run": run,
            "insight": "Query in Loop",
            "severity": severity,
            "status": "Open",
            "app": r.app or "custom",
            "ref_doctype": "Database",
            "impact_ms_at_peak": round(r.total_ms, 2),
            "file_path": r.callsite_file or "unknown",
            "line_no": r.callsite_line or 1,
            "evidence_json": json.dumps({
                "fingerprint_hash": r.fingerprint_hash,
                "count": r.count,
                "total_ms": round(r.total_ms, 2),
                "p95_ms": round(r.p95_ms, 2),
                "normalized_sql": r.normalized_sql[:400] if r.normalized_sql else "",
                "recommendation": "Batch database queries using frappe.get_all or IN clauses rather than querying inside loop iterations.",
            }),
        })

    return findings

