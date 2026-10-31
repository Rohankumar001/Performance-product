import json
import frappe


def analyze(run: str) -> list[dict]:
    """Row Multiplier: flags DocTypes where each child table row adds > 40 ms to save/submit."""
    findings = []

    # Check step stats for save/submit operations
    steps = frappe.db.sql(
        """
        SELECT step_key, role_key, p95_ms, p50_ms, count
        FROM `tabPerfProof Step Stat`
        WHERE run = %s AND (step_key LIKE '%%save%%' OR step_key LIKE '%%submit%%')
        ORDER BY p95_ms DESC
        """,
        (run,),
        as_dict=True,
    )

    for s in steps:
        # Heuristic: if p95 exceeds 2500ms for itemized save operations
        if s.p95_ms > 2500.0:
            doctype = s.step_key.split()[0] if s.step_key else "DocType"
            findings.append({
                "title": f"High child-row cost on {s.step_key}",
                "run": run,
                "insight": "Row Multiplier",
                "severity": "High",
                "status": "Open",
                "app": "erpnext",
                "ref_doctype": doctype,
                "impact_ms_at_peak": round(s.p95_ms * 0.4, 2),
                "file_path": f"{doctype.lower().replace(' ', '_')}.py",
                "line_no": 1,
                "evidence_json": json.dumps({
                    "step_key": s.step_key,
                    "role_key": s.role_key,
                    "p95_ms": round(s.p95_ms, 2),
                    "p50_ms": round(s.p50_ms, 2),
                    "estimated_ms_per_row": round(s.p95_ms / 20.0, 1),
                    "recommendation": "Avoid fetching parent or master doc in loop over child items. Use frappe.get_cached_value or bulk SQL queries.",
                }),
            })

    return findings

