import json
import frappe


def analyze(run: str) -> list[dict]:
    """Repeated Work: flags identical queries or computations executed >= 5 times in a request."""
    findings = []

    queries = frappe.db.sql(
        """
        SELECT fingerprint_hash, app, callsite_file, callsite_line,
               count, total_ms, p95_ms, normalized_sql
        FROM `tabPerfProof Query Stat`
        WHERE run = %s AND count >= 5
        ORDER BY count DESC, total_ms DESC
        LIMIT 25
        """,
        (run,),
        as_dict=True,
    )

    for q in queries:
        avg_ms = q.total_ms / max(q.count, 1)
        wasted_ms = (q.count - 1) * avg_ms
        if wasted_ms >= 100.0 or q.count >= 10:
            severity = "High" if wasted_ms > 500.0 else "Medium"
            findings.append({
                "title": f"Repeated query: {q.count} calls ({round(wasted_ms, 1)}ms wasted)",
                "run": run,
                "insight": "Repeated Work",
                "severity": severity,
                "status": "Open",
                "app": q.app or "custom",
                "ref_doctype": "Database",
                "impact_ms_at_peak": round(wasted_ms, 2),
                "file_path": q.callsite_file or "unknown",
                "line_no": q.callsite_line or 1,
                "evidence_json": json.dumps({
                    "fingerprint_hash": q.fingerprint_hash,
                    "call_count": q.count,
                    "total_ms": round(q.total_ms, 2),
                    "wasted_ms": round(wasted_ms, 2),
                    "normalized_sql": q.normalized_sql[:300] if q.normalized_sql else "",
                    "recommendation": "Use frappe.local request cache or frappe.get_cached_value to avoid redundant DB hits in the same request.",
                }),
            })

    return findings

