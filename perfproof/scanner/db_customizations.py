import frappe
from perfproof.scanner.js_rules import scan_js_code
from perfproof.scanner.python_rules import scan_python_code


def scan_db_customizations() -> list[dict]:
    """Scan customizations residing directly inside the site database."""
    findings = []

    # 1. Server Scripts
    if frappe.db.has_table("Server Script"):
        scripts = frappe.get_all(
            "Server Script",
            filters={"disabled": 0},
            fields=["name", "script_type", "reference_doctype", "script"],
        )
        for row in scripts:
            script_findings = scan_python_code(
                row.get("script", ""),
                file_path=f"Server Script: {row.name}",
                app_name="Server Script",
            )
            for f in script_findings:
                f["source_type"] = "Server Script"
                f["source_name"] = row.name
                f["ref_doctype"] = row.reference_doctype
            findings.extend(script_findings)

    # 2. Client Scripts
    if frappe.db.has_table("Client Script"):
        client_scripts = frappe.get_all(
            "Client Script",
            filters={"enabled": 1},
            fields=["name", "dt", "script"],
        )
        for cs in client_scripts:
            cs_findings = scan_js_code(
                cs.get("script", ""),
                source_name=f"Client Script: {cs.name} ({cs.dt})",
            )
            for f in cs_findings:
                f["ref_doctype"] = cs.dt
            findings.extend(cs_findings)

    # 3. Custom Fields (fetch_from chains > 2)
    if frappe.db.has_table("Custom Field"):
        custom_fields = frappe.get_all(
            "Custom Field",
            filters=[["fetch_from", "is", "set"]],
            fields=["name", "dt", "fieldname", "fetch_from"],
        )
        for cf in custom_fields:
            parts = (cf.fetch_from or "").split(".")
            if len(parts) > 2:
                findings.append(
                    {
                        "rule_id": "PP-CF-001",
                        "severity": "Medium",
                        "source_type": "Custom Field",
                        "source_name": cf.name,
                        "app": "custom",
                        "ref_doctype": cf.dt,
                        "file_path": f"Custom Field: {cf.name}",
                        "line_no": 1,
                        "message": f"Deep fetch_from chain `{cf.fetch_from}` on `{cf.dt}.{cf.fieldname}` incurs multiple joins/queries per row save.",
                        "suggested_test_action": "Denormalize or reduce fetch_from depth to max 1 hop.",
                    }
                )

    # 4. Reports without date filters on transactional DocTypes
    if frappe.db.has_table("Report"):
        query_reports = frappe.get_all(
            "Report",
            filters={"report_type": "Query Report", "disabled": 0},
            fields=["name", "ref_doctype", "query"],
        )
        for qr in query_reports:
            query = (qr.query or "").lower()
            if qr.ref_doctype in {"Sales Order", "Sales Invoice", "Stock Entry", "GL Entry", "Stock Ledger Entry"}:
                if "date" not in query and "posting_date" not in query and "where" not in query:
                    findings.append(
                        {
                            "rule_id": "PP-RP-001",
                            "severity": "High",
                            "source_type": "Report",
                            "source_name": qr.name,
                            "app": "custom",
                            "ref_doctype": qr.ref_doctype,
                            "file_path": f"Report: {qr.name}",
                            "line_no": 1,
                            "message": f"Query Report `{qr.name}` lacks a default date filter on high-volume DocType `{qr.ref_doctype}`, risking full table scans.",
                            "suggested_test_action": "Add a mandatory default date filter in report settings.",
                        }
                    )

    # 5. Scheduled Jobs (running every minute)
    if frappe.db.has_table("Scheduled Job Type"):
        min_jobs = frappe.get_all(
            "Scheduled Job Type",
            filters={"frequency": "All", "stopped": 0},
            fields=["name", "method"],
        )
        for job in min_jobs:
            findings.append(
                {
                    "rule_id": "PP-SJ-001",
                    "severity": "High",
                    "source_type": "Scheduler Job",
                    "source_name": job.name,
                    "app": "custom",
                    "file_path": job.method or job.name,
                    "line_no": 1,
                    "message": f"Scheduled job `{job.name}` runs every minute. Under peak load, overlapping executions can starve background workers.",
                    "suggested_test_action": "Increase interval to hourly or offload work to an event-triggered queue.",
                }
            )

    return findings

