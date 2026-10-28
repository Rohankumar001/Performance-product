import sys
import frappe
from perfproof.safety.guard import assert_stage_site


@frappe.whitelist()
def get_settings():
    """Retrieve PerfProof configuration and environment diagnostics."""
    if frappe.session.user == "Guest":
        frappe.throw("Authentication required", frappe.AuthenticationError)

    roles = frappe.get_roles()
    if not ({"PerfProof Viewer", "PerfProof Developer", "PerfProof Manager", "System Manager"} & set(roles)):
        frappe.throw("Access denied: PerfProof role required", frappe.PermissionError)

    doc = frappe.get_single("PerfProof Settings")
    settings_dict = doc.as_dict()

    # Mask API keys unless System Manager
    if "System Manager" not in roles:
        if settings_dict.get("ai_api_key"):
            settings_dict["ai_api_key"] = "••••••••••••"

    is_stage = frappe.conf.get("perfproof_mode") == "stage"

    env_info = {
        "site": frappe.local.site,
        "is_stage": is_stage,
        "mode": frappe.conf.get("perfproof_mode", "production"),
        "python_version": sys.version.split()[0],
        "frappe_version": frappe.__version__,
        "user": frappe.session.user,
        "can_edit": bool({"PerfProof Manager", "System Manager"} & set(roles)),
    }

    return {
        "settings": settings_dict,
        "environment": env_info,
    }


@frappe.whitelist()
def save_settings(settings: dict | None = None):
    """Save PerfProof Settings."""
    assert_stage_site()
    frappe.only_for(("PerfProof Manager", "System Manager"))

    if not settings:
        settings = frappe.form_dict.get("settings")

    if isinstance(settings, str):
        import json
        settings = json.loads(settings)

    if not isinstance(settings, dict):
        frappe.throw("Invalid settings payload")

    doc = frappe.get_single("PerfProof Settings")
    for field, val in settings.items():
        if field in doc.meta.get_valid_columns():
            # If masked value, don't overwrite
            if field == "ai_api_key" and val == "••••••••••••":
                continue
            doc.set(field, val)

    doc.save()
    frappe.db.commit()
    return {"message": "Settings updated successfully", "status": "ok"}

