import frappe
import frappe.sessions

no_cache = 1


def get_context(context):
    """Boot context for PerfProof Vue 3 SPA."""
    if frappe.session.user == "Guest":
        frappe.local.flags.redirect_location = "/login?redirect-to=/perfproof"
        raise frappe.Redirect

    roles = frappe.get_roles()
    has_perfproof_role = any(r.startswith("PerfProof") for r in roles) or "System Manager" in roles
    if not has_perfproof_role:
        frappe.throw("Access denied: You need a PerfProof role to access the performance dashboard.", frappe.PermissionError)

    can_see_code = bool({"PerfProof Manager", "PerfProof Developer", "System Manager"} & set(roles))

    csrf_token = ""
    try:
        csrf_token = frappe.sessions.get_csrf_token()
    except Exception:
        csrf_token = getattr(frappe.session, "csrf_token", "")

    context["build_version"] = frappe.generate_hash(length=8)
    context["boot"] = {
        "csrf_token": csrf_token,
        "user": frappe.session.user,
        "roles": roles,
        "site_name": frappe.local.site,
        "can_see_code": can_see_code,
    }
    return context

