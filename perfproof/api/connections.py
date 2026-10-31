import json
import frappe
from frappe import _
from perfproof.connect.probe import probe_connection


@frappe.whitelist()
def ensure_local_admin_keys():
    """Ensure Administrator on the local bench has an API key and secret for testing."""
    user = frappe.get_doc("User", "Administrator")
    api_secret = frappe.generate_hash(length=15)
    if not user.api_key:
        user.api_key = frappe.generate_hash(length=15)
    user.api_secret = api_secret
    user.save(ignore_permissions=True)
    frappe.db.commit()
    return {"api_key": user.api_key, "api_secret": api_secret}


@frappe.whitelist()
def list_connections():
    """List all configured PerfProof connections."""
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
            "connection_status",
            "detected_frappe_version",
            "last_tested_on",
            "last_error",
        ],
        order_by="creation desc",
    )
    return conns


@frappe.whitelist()
def get_connection(name: str):
    """Retrieve details of a single connection."""
    if not frappe.db.exists("PerfProof Connection", name):
        frappe.throw(_("Connection {0} not found").format(name), frappe.DoesNotExistError)

    doc = frappe.get_doc("PerfProof Connection", name)
    doc_dict = doc.as_dict()
    # Mask secrets
    doc_dict["api_secret"] = "••••••••" if doc.api_secret else ""
    doc_dict["git_token"] = "••••••••" if doc.git_token else ""
    return doc_dict


@frappe.whitelist()
def save_connection(data: str | dict):
    """Create or update a PerfProof Connection."""
    if isinstance(data, str):
        data = json.loads(data)

    name = data.get("name") or data.get("connection_name")
    if name and frappe.db.exists("PerfProof Connection", name):
        doc = frappe.get_doc("PerfProof Connection", name)
        valid_fields = {df.fieldname for df in doc.meta.fields}
        for k, v in data.items():
            if k in ("api_secret", "git_token") and v == "••••••••":
                continue  # Keep existing secret
            if k in valid_fields:
                setattr(doc, k, v)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc({
            "doctype": "PerfProof Connection",
            **data
        })
        doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name, "status": "Saved"}


@frappe.whitelist()
def test_connection_live(data: str | dict | None = None, name: str | None = None):
    """Test connection live from wizard form data or saved connection name."""
    if name and frappe.db.exists("PerfProof Connection", name):
        doc = frappe.get_doc("PerfProof Connection", name)
        return doc.test_connection()

    if isinstance(data, str):
        data = json.loads(data)

    if not data:
        frappe.throw(_("No connection data provided for test."))

    # Create an in-memory document to probe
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
