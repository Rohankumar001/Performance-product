import os
import json
import frappe
from frappe.model.document import Document
from frappe import _


class PerfProofConnection(Document):
    def validate(self):
        # Normalize site URL
        if self.site_url:
            self.site_url = self.site_url.strip().rstrip("/")
            if not self.site_url.startswith(("http://", "https://")):
                self.site_url = f"http://{self.site_url}"

        # Default local bench path if Mode is Local
        if self.mode == "Local" and not self.local_bench_path:
            self.local_bench_path = frappe.utils.get_bench_path() or os.path.expanduser("~/perfproof-bench")

        # Safety: Production site warning/block if unconfirmed
        if self.environment_type == "Production" and not self.confirmed_test_site:
            self.connection_status = "Blocked"
            self.last_error = _(
                "Production environment is blocked from load testing without explicit confirmation."
            )

    @frappe.whitelist()
    def test_connection(self):
        """Test API connectivity and source code integration."""
        from perfproof.connect.probe import probe_connection

        result = probe_connection(self)
        self.connection_status = result.get("status", "Failed")
        self.last_tested_on = frappe.utils.now_datetime()
        self.detected_frappe_version = result.get("frappe_version")
        self.detected_apps = json.dumps(result.get("apps", []))
        self.available_capabilities = json.dumps(result.get("capabilities", []))
        self.source_path = result.get("source_path")
        self.last_error = result.get("error", "")

        self.save(ignore_permissions=True)
        frappe.db.commit()

        return result

