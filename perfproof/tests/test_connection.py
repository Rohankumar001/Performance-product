import unittest
import frappe
from perfproof.api.connections import test_connection_live, save_connection, list_connections


class TestPerfProofConnection(unittest.TestCase):
    def test_local_bench_probe(self):
        """Test that local bench connection probe detects environment, apps and capabilities."""
        admin_doc = frappe.get_doc("User", "Administrator")
        api_key = admin_doc.api_key
        api_secret = admin_doc.get_password("api_secret")

        data = {
            "connection_name": "Test Local Bench",
            "mode": "Local",
            "environment_type": "Local",
            "site_url": "http://pp.localhost:8004",
            "api_key": api_key,
            "api_secret": api_secret,
            "confirmed_test_site": 1,
            "local_bench_path": frappe.utils.get_bench_path(),
        }

        res = test_connection_live(data=data)
        self.assertEqual(res.get("status"), "Connected")
        self.assertEqual(res.get("user"), "Administrator")
        self.assertIn("frappe", res.get("apps", []))
        self.assertIn("perfproof", res.get("apps", []))
        self.assertIn("REST API Testing", res.get("capabilities", []))

    def test_production_safety_block(self):
        """Test that unconfirmed production environment is blocked immediately."""
        data = {
            "connection_name": "Accidental Prod",
            "mode": "Remote Only",
            "environment_type": "Production",
            "site_url": "https://erp.acme-production.com",
            "api_key": "some_key",
            "api_secret": "some_secret",
            "confirmed_test_site": 0,
        }

        res = test_connection_live(data=data)
        self.assertEqual(res.get("status"), "Blocked")
        self.assertIn("Production", res.get("error", ""))

    def test_invalid_credentials_error(self):
        """Test that invalid credentials give a clear message rather than a stack trace."""
        data = {
            "connection_name": "Wrong Credentials",
            "mode": "Local",
            "environment_type": "Staging",
            "site_url": "http://pp.localhost:8004",
            "api_key": "wrong_user",
            "api_secret": "wrong_password",
            "confirmed_test_site": 1,
        }

        res = test_connection_live(data=data)
        self.assertEqual(res.get("status"), "Failed")
        self.assertIn("Authentication failed", res.get("error", ""))

