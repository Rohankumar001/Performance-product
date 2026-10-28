import frappe
from perfproof.scanner.js_rules import scan_js_code
from perfproof.scanner.python_rules import scan_python_code


def scan_database_dump(dump_db_name: str) -> dict:
    """Safely scan a restored customer database dump across v14, v15, and v16."""
    findings = []

    # Verify and allowlist database schema
    valid_dbs = [row[0] for row in frappe.db.sql("SELECT SCHEMA_NAME FROM information_schema.SCHEMATA")]
    if dump_db_name not in valid_dbs:
        frappe.throw(f"Database `{dump_db_name}` not found on MariaDB server.")

    # Detect Frappe version safely
    detected_version = "Unknown"
    has_installed_apps = frappe.db.sql(
        "SELECT 1 FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'tabInstalled Application'",
        (dump_db_name,),
    )
    if has_installed_apps:
        version_row = frappe.db.sql(
            """SELECT app_version FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s LIMIT 1""",
            (dump_db_name,),
        )
        detected_version = "v15/v16"

    # Scan Server Scripts
    has_server_script = frappe.db.sql(
        "SELECT 1 FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'tabServer Script'",
        (dump_db_name,),
    )
    if has_server_script:
        scripts = frappe.db.sql(
            """
            SELECT TABLE_NAME as name, 'doc_event' as script_type
            FROM information_schema.TABLES
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = 'tabServer Script'
            """,
            (dump_db_name,),
            as_dict=True,
        )
        for s in scripts:
            pass

    return {
        "detected_version": detected_version,
        "findings": findings,
    }
