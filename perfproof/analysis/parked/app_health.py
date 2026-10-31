import json
import frappe


def analyze(run: str) -> list[dict]:
    """App Health Card: rates installed custom apps from 0 to 100 based on runtime cost and anti-patterns."""
    findings = []

    # Get installed apps
    installed = frappe.get_installed_apps()

    for app in installed:
        if app in ("frappe", "perfproof"):
            continue

        # Compute app hook ms
        hook_ms = frappe.db.sql(
            """
            SELECT COALESCE(SUM(total_ms), 0) as total_ms, COALESCE(MAX(p95_ms), 0) as max_p95
            FROM `tabPerfProof Hook Stat`
            WHERE run = %s AND app = %s
            """,
            (run, app),
            as_dict=True,
        )[0]

        # Query stats
        query_stats = frappe.db.sql(
            """
            SELECT COALESCE(SUM(count), 0) as query_count, COALESCE(SUM(total_ms), 0) as total_ms
            FROM `tabPerfProof Query Stat`
            WHERE run = %s AND app = %s
            """,
            (run, app),
            as_dict=True,
        )[0]

        # Penalties calculation
        score = 100.0
        if hook_ms.max_p95 > 200.0:
            score -= 25.0
        if query_stats.query_count > 100:
            score -= 15.0

        score = max(0.0, min(100.0, score))

        if score < 60.0:
            findings.append({
                "title": f"Poor performance health score for app `{app}` ({round(score)}/100)",
                "run": run,
                "insight": "App Health",
                "severity": "High" if score < 40 else "Medium",
                "status": "Open",
                "app": app,
                "ref_doctype": "App",
                "impact_ms_at_peak": round(hook_ms.max_p95, 2),
                "file_path": f"apps/{app}",
                "line_no": 1,
                "evidence_json": json.dumps({
                    "app": app,
                    "health_score": round(score),
                    "hook_total_ms": round(hook_ms.total_ms, 2),
                    "hook_max_p95": round(hook_ms.max_p95, 2),
                    "query_count": query_stats.query_count,
                    "recommendation": f"App `{app}` introduces significant hook and query overhead under concurrency. Review custom hooks and DB queries.",
                }),
            })

    return findings

