import json
import frappe


def analyze(run: str) -> list[dict]:
    """Role Speed Difference: flags steps where business roles are > 1.5x slower than Administrator."""
    findings = []

    # Get steps where both Administrator and a non-admin role ran
    admin_steps = frappe.db.sql(
        """
        SELECT step_key, p50_ms, p95_ms
        FROM `tabPerfProof Step Stat`
        WHERE run = %s AND (role_key = 'Administrator' OR role_key = 'System Manager')
        """,
        (run,),
        as_dict=True,
    )
    admin_map = {s.step_key: s for s in admin_steps}

    user_steps = frappe.db.sql(
        """
        SELECT step_key, role_key, p50_ms, p95_ms
        FROM `tabPerfProof Step Stat`
        WHERE run = %s AND role_key NOT IN ('Administrator', 'System Manager')
        """,
        (run,),
        as_dict=True,
    )

    for s in user_steps:
        adm = admin_map.get(s.step_key)
        if adm and adm.p50_ms > 0:
            ratio = s.p50_ms / adm.p50_ms
            diff_ms = s.p50_ms - adm.p50_ms
            if ratio >= 1.5 and diff_ms >= 100.0:
                findings.append({
                    "title": f"Permission overhead for {s.role_key} on {s.step_key} ({round(ratio, 1)}x slower than admin)",
                    "run": run,
                    "insight": "Role Speed",
                    "severity": "Medium",
                    "status": "Open",
                    "app": "frappe",
                    "ref_doctype": "DocPerm",
                    "impact_ms_at_peak": round(diff_ms, 2),
                    "file_path": "frappe/permissions.py",
                    "line_no": 1,
                    "evidence_json": json.dumps({
                        "step_key": s.step_key,
                        "role_key": s.role_key,
                        "user_p50_ms": round(s.p50_ms, 2),
                        "admin_p50_ms": round(adm.p50_ms, 2),
                        "overhead_ms": round(diff_ms, 2),
                        "slowdown_factor": f"{round(ratio, 1)}x",
                        "recommendation": "Review user permissions, match_conditions, and custom permission queries on this DocType.",
                    }),
                })

    return findings

