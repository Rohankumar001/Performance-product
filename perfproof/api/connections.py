import json
import frappe
from frappe import _
from perfproof.connect.probe import probe_connection


@frappe.whitelist()
def ensure_local_admin_keys():
    """Ensure Administrator on the local bench has an API key and secret for testing.
    Reuses existing credentials if already generated to prevent breaking stored connections.
    """
    user = frappe.get_doc("User", "Administrator")
    existing_secret = None
    if user.api_key:
        try:
            existing_secret = user.get_password("api_secret")
        except Exception:
            existing_secret = None

    if user.api_key and existing_secret:
        return {"api_key": user.api_key, "api_secret": existing_secret}

    if not user.api_key:
        user.api_key = frappe.generate_hash(length=15)
    new_secret = frappe.generate_hash(length=15)
    user.api_secret = new_secret
    user.save(ignore_permissions=True)
    frappe.db.commit()
    return {"api_key": user.api_key, "api_secret": new_secret}


@frappe.whitelist()
def list_connections():
    """List all configured PerfProof connections with complete metadata."""
    conns = frappe.get_all(
        "PerfProof Connection",
        fields=[
            "name",
            "connection_name",
            "mode",
            "environment_type",
            "confirmed_test_site",
            "site_url",
            "site_name",
            "api_key",
            "verify_ssl",
            "local_bench_path",
            "git_repo_url",
            "git_branch",
            "source_path",
            "connection_status",
            "detected_frappe_version",
            "detected_apps",
            "available_capabilities",
            "last_tested_on",
            "last_error",
            "creation",
            "modified",
        ],
        order_by="creation desc",
    )
    for c in conns:
        c["has_secret"] = bool(frappe.db.get_value(
            "__Auth",
            {"doctype": "PerfProof Connection", "name": c["name"], "fieldname": "api_secret"},
            "password"
        ))
    return conns


@frappe.whitelist()
def get_connection(name: str):
    """Retrieve details of a single connection."""
    if not frappe.db.exists("PerfProof Connection", name):
        frappe.throw(_("Connection {0} not found").format(name), frappe.DoesNotExistError)

    doc = frappe.get_doc("PerfProof Connection", name)
    doc_dict = doc.as_dict()
    has_secret = bool(frappe.db.get_value(
        "__Auth",
        {"doctype": "PerfProof Connection", "name": doc.name, "fieldname": "api_secret"},
        "password"
    ))
    has_git_token = bool(frappe.db.get_value(
        "__Auth",
        {"doctype": "PerfProof Connection", "name": doc.name, "fieldname": "git_token"},
        "password"
    ))
    doc_dict["has_secret"] = has_secret
    doc_dict["has_git_token"] = has_git_token
    doc_dict["api_secret"] = "••••••••" if has_secret else ""
    doc_dict["git_token"] = "••••••••" if has_git_token else ""
    return doc_dict


@frappe.whitelist()
def save_connection(data: str | dict):
    """Create or update a PerfProof Connection and persist verification status."""
    if isinstance(data, str):
        data = json.loads(data)

    name = data.get("name") or data.get("connection_name")
    if name and frappe.db.exists("PerfProof Connection", name):
        doc = frappe.get_doc("PerfProof Connection", name)
        valid_fields = {df.fieldname for df in doc.meta.fields}
        for k, v in data.items():
            if k in ("api_secret", "git_token"):
                # Only update secret if user provided a new unmasked secret string
                if v and "•" not in str(v) and "*" not in str(v):
                    setattr(doc, k, v)
            elif k in valid_fields:
                setattr(doc, k, v)
        doc.save(ignore_permissions=True)
    else:
        clean_data = {}
        for k, v in data.items():
            if k in ("api_secret", "git_token") and ("•" in str(v) or "*" in str(v)):
                continue
            clean_data[k] = v
        doc = frappe.get_doc({
            "doctype": "PerfProof Connection",
            **clean_data
        })
        doc.insert(ignore_permissions=True)

    # Immediately verify and store live status
    probe_result = doc.test_connection()
    frappe.db.commit()
    return {"name": doc.name, "status": "Saved", "probe": probe_result, "doc": doc.as_dict()}


@frappe.whitelist()
def test_connection_live(data: str | dict | None = None, name: str | None = None):
    """Test connection live from wizard form data or saved connection name.
    If the connection is already saved in the database, uses the stored credentials.
    """
    if isinstance(data, str):
        data = json.loads(data)

    conn_name = name or (data.get("name") if isinstance(data, dict) else None) or (data.get("connection_name") if isinstance(data, dict) else None)

    # Saved connection scenario: use stored doc and update any tested fields
    if conn_name and frappe.db.exists("PerfProof Connection", conn_name):
        doc = frappe.get_doc("PerfProof Connection", conn_name)
        if isinstance(data, dict):
            valid_fields = {df.fieldname for df in doc.meta.fields}
            for k, v in data.items():
                if k in ("api_secret", "git_token"):
                    # Only override stored secret if user explicitly entered a new non-masked password
                    if v and "•" not in str(v) and "*" not in str(v):
                        setattr(doc, k, v)
                elif k in valid_fields:
                    setattr(doc, k, v)
        return doc.test_connection()

    if not data:
        frappe.throw(_("No connection data provided for test."))

    # Unsaved connection: probe in-memory
    mock_doc = frappe.new_doc("PerfProof Connection")
    valid_fields = {df.fieldname for df in mock_doc.meta.fields} | {"name", "doctype"}
    for k, v in data.items():
        if k in valid_fields:
            setattr(mock_doc, k, v)

    result = probe_connection(mock_doc)
    return result


@frappe.whitelist()
def delete_connection(name: str):
    """Delete a connection."""
    if frappe.db.exists("PerfProof Connection", name):
        frappe.delete_doc("PerfProof Connection", name, force=True)
        frappe.db.commit()
    return {"status": "Deleted"}
