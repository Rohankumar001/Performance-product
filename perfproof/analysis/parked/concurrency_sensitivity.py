import json
import frappe


def analyze(run: str) -> list[dict]:
    """Concurrency Sensitivity: flags queries whose latency degrades > 3x from baseline to peak."""
    findings = []

    # Get max and min stage numbers for run
    stages = frappe.db.sql(
        """
        SELECT MIN(stage_no) as min_stage, MAX(stage_no) as max_stage
        FROM `tabPerfProof Query Stat`
        WHERE run = %s
        """,
        (run,),
        as_dict=True,
    )

    if not stages or not stages[0].min_stage or stages[0].min_stage == stages[0].max_stage:
        return findings

    min_stage = stages[0].min_stage
    max_stage = stages[0].max_stage

    # Query fingerprints present in both baseline and peak
    rows = frappe.db.sql(
        """
        SELECT b.fingerprint_hash, b.app, b.callsite_file, b.callsite_line, b.normalized_sql,
               b.p95_ms as baseline_p95, p.p95_ms as peak_p95, p.count as peak_count
        FROM `tabPerfProof Query Stat` b
        JOIN `tabPerfProof Query Stat` p
          ON b.run = p.run AND b.fingerprint_hash = p.fingerprint_hash
        WHERE b.run = %s AND b.stage_no = %s AND p.stage_no = %s
          AND p.p95_ms > 50.0 AND (p.p95_ms / GREATEST(b.p95_ms, 1.0)) >= 3.0
        ORDER BY (p.p95_ms / GREATEST(b.p95_ms, 1.0)) DESC
        LIMIT 20
        """,
        (run, min_stage, max_stage),
        as_dict=True,
    )

    for r in rows:
        ratio = round(r.peak_p95 / max(r.baseline_p95, 1.0), 1)
        severity = "Critical" if ratio > 6.0 else "High"

        findings.append({
            "title": f"Concurrency sensitive query ({ratio}x slower under load)",
            "run": run,
            "insight": "Concurrency Sensitivity",
            "severity": severity,
            "status": "Open",
            "app": r.app or "custom",
            "ref_doctype": "Database",
            "impact_ms_at_peak": round(r.peak_p95 - r.baseline_p95, 2),
            "file_path": r.callsite_file or "database",
            "line_no": r.callsite_line or 1,
            "evidence_json": json.dumps({
                "fingerprint_hash": r.fingerprint_hash,
                "baseline_p95_ms": round(r.baseline_p95, 2),
                "peak_p95_ms": round(r.peak_p95, 2),
                "slowdown_ratio": f"{ratio}x",
                "normalized_sql": r.normalized_sql[:300] if r.normalized_sql else "",
                "recommendation": "Query experiences lock waits, disk spills, or CPU contention under concurrency. Add indexes or reduce lock holding time.",
            }),
        })

    return findings

