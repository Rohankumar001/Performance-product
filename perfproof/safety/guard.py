import frappe
from frappe import _


class PerfProofBlocked(frappe.ValidationError):
    pass


def assert_stage_site():
    """Assert that current site is explicitly designated as a stage/UAT environment."""
    mode = frappe.conf.get("perfproof_mode")
    if mode != "stage":
        frappe.throw(
            _(
                "PerfProof load testing and tracing is disabled on this site. "
                "Set perfproof_mode = stage in site_config.json on a STAGE/UAT site only."
            ),
            PerfProofBlocked,
        )

    url = (frappe.utils.get_url() or "").lower()
    raw = frappe.db.get_single_value("PerfProof Settings", "production_hosts") or ""
    for host in (h.strip().lower() for h in raw.splitlines()):
        if host and host in url:
            frappe.throw(
                _("This site matches a configured production host ({0}). Load testing blocked.").format(host),
                PerfProofBlocked,
            )

