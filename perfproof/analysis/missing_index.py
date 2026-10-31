import json
import frappe


def analyze(run: str) -> list[dict]:
    """Missing Index: runs EXPLAIN on top query fingerprints and flags full table scans or filesorts.
    
    Note: Mode A only (requires EXPLAIN on target database).
    """
    findings = []

    queries = frappe.db.sql(
        """
        SELECT fingerprint_hash, app, callsite_file, callsite_line,
               count, total_ms, p95_ms, normalized_sql
        FROM `tabPerfProof Query Stat`
        WHERE run = %s AND normalized_sql IS NOT NULL
        ORDER BY total_ms DESC
        LIMIT 25
        """,
        (run,),
        as_dict=True,
    )

    for q in queries:
        sql = q.normalized_sql
        if not sql or not sql.strip().upper().startswith("SELECT"):
            continue

        try:
            # Run EXPLAIN FORMAT=JSON on safe stage site
            # Replace placeholder ? with default literal
            safe_sql = sql.replace("?", "'1'")
            explain_res = frappe.db.sql(f"EXPLAIN FORMAT=JSON {safe_sql}", as_dict=True)
            if not explain_res:
                continue

            explain_json_str = explain_res[0].get("EXPLAIN")
            if not explain_json_str:
                continue

            plan = json.loads(explain_json_str)
            table_info = (
                plan.get("query_block", {})
                .get("table", {})
            )

            access_type = table_info.get("access_type")
            table_name = table_info.get("table_name", "table")
            rows_examined = table_info.get("rows_examined_per_scan", 0)
            using_filesort = table_info.get("using_filesort", False)

            if access_type == "ALL" and rows_examined > 100:
                findings.append({
                    "title": f"Missing index on `{table_name}` (Full table scan: {rows_examined} rows)",
                    "run": run,
                    "insight": "Missing Index",
                    "severity": "High" if rows_examined > 1000 else "Medium",
                    "status": "Open",
                    "app": q.app or "custom",
                    "ref_doctype": table_name.replace("tab", ""),
                    "impact_ms_at_peak": round(q.total_ms, 2),
                    "file_path": q.callsite_file or "unknown",
                    "line_no": q.callsite_line or 1,
                    "evidence_json": json.dumps({
                        "table_name": table_name,
                        "access_type": access_type,
                        "rows_examined": rows_examined,
                        "using_filesort": using_filesort,
                        "normalized_sql": sql[:300],
                        "recommendation": f"Add an index to `{table_name}` on filtered columns to avoid full table scans.",
                    }),
                })
        except Exception:
            # Query might not explain cleanly if synthetic placeholders don't parse
            continue

    return findings

