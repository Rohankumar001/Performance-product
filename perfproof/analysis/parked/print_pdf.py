import json
import frappe


def analyze(run: str) -> list[dict]:
    """Print/PDF Breakdown: flags slow Jinja rendering or wkhtmltopdf overhead."""
    findings = []

    steps = frappe.db.sql(
        """
        SELECT step_key, role_key, p95_ms, p50_ms, count
        FROM `tabPerfProof Step Stat`
        WHERE run = %s AND (step_key LIKE '%%pdf%%' OR step_key LIKE '%%print%%')
        """,
        (run,),
        as_dict=True,
    )

    for s in steps:
        if s.p95_ms > 3000.0:
            severity = "Critical" if s.p95_ms > 6000.0 else "High"
            findings.append({
                "title": f"Slow PDF / Print rendering: {s.step_key} (p95: {round(s.p95_ms/1000, 2)}s)",
                "run": run,
                "insight": "Print PDF",
                "severity": severity,
                "status": "Open",
                "app": "frappe",
                "ref_doctype": "Print Format",
                "impact_ms_at_peak": round(s.p95_ms, 2),
                "file_path": "frappe/utils/pdf.py",
                "line_no": 1,
                "evidence_json": json.dumps({
                    "step_key": s.step_key,
                    "p95_ms": round(s.p95_ms, 2),
                    "count": s.count,
                    "recommendation": "Offload PDF generation to background workers or dedicated sidecar, optimize images, and simplify CSS.",
                }),
            })

    return findings

