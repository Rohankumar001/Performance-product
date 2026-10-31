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

    def test_saved_connection_persistence_and_masked_secret(self):
        """Test that saved connection persists in DB and test_connection_live works with masked dots."""
        from perfproof.api.connections import delete_connection

        admin_doc = frappe.get_doc("User", "Administrator")
        api_key = admin_doc.api_key
        api_secret = admin_doc.get_password("api_secret")
        test_conn_name = "Persistent Test Unit Connection"

        # 1. Clean up if exists
        if frappe.db.exists("PerfProof Connection", test_conn_name):
            delete_connection(test_conn_name)

        # 2. Save new connection
        save_res = save_connection({
            "connection_name": test_conn_name,
            "mode": "Local",
            "environment_type": "Local",
            "site_url": "http://pp.localhost:8004",
            "api_key": api_key,
            "api_secret": api_secret,
            "confirmed_test_site": 1,
            "local_bench_path": frappe.utils.get_bench_path(),
        })
        self.assertEqual(save_res.get("status"), "Saved")

        # 3. Verify it persists in database
        self.assertTrue(frappe.db.exists("PerfProof Connection", test_conn_name))

        # 4. Test connection using masked dots (as sent from frontend)
        masked_res = test_connection_live(data={
            "connection_name": test_conn_name,
            "site_url": "http://pp.localhost:8004",
            "api_key": api_key,
            "api_secret": "••••••••",
        })
        self.assertEqual(masked_res.get("status"), "Connected")
        self.assertIn("frappe", masked_res.get("apps", []))

        # 5. It must remain stored in database until removed manually
        self.assertTrue(frappe.db.exists("PerfProof Connection", test_conn_name))

        # 6. Delete manually
        del_res = delete_connection(test_conn_name)
        self.assertEqual(del_res.get("status"), "Deleted")
        self.assertFalse(frappe.db.exists("PerfProof Connection", test_conn_name))


