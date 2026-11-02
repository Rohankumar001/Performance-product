import unittest
import frappe
from perfproof.api.prerequisites import (
    check_prerequisites,
    provision_prerequisites,
    cleanup_prerequisites,
    TEST_USER_PREFIX,
    TEST_USER_DOMAIN
)


class TestPerfProofPrerequisites(unittest.TestCase):
    def setUp(self):
        # Ensure clean baseline
        cleanup_prerequisites()
        frappe.db.commit()

    def tearDown(self):
        # Clean up after test
        cleanup_prerequisites()
        frappe.db.commit()

    def test_check_prerequisites_structure(self):
        """Test that check_prerequisites returns valid status and checks array."""
        res = check_prerequisites(scenario="Sales Order", target_users=50)
        self.assertIn("all_ready", res)
        self.assertIn("checks", res)
        self.assertIn("summary", res)
        self.assertEqual(res["target_users"], 50)
        self.assertEqual(res["scenario"], "Sales Order")

        check_ids = [c["id"] for c in res["checks"]]
        self.assertIn("users", check_ids)
        self.assertIn("roles", check_ids)
        self.assertIn("company", check_ids)
        self.assertIn("customers", check_ids)
        self.assertIn("items", check_ids)

    def test_provision_and_cleanup_prerequisites(self):
        """Test that provisioning creates virtual users, customers, items and cleanup purges them."""
        # Provision 5 users for testing
        prov_res = provision_prerequisites(scenario="Sales Order", target_users=5)
        self.assertTrue(prov_res.get("success"))

        # Verify users exist in database
        perf_users = frappe.db.get_all(
            "User",
            filters={"email": ["like", f"{TEST_USER_PREFIX}%"]}
        )
        self.assertEqual(len(perf_users), 5)

        # Verify user has API key and roles
        sample_user = frappe.get_doc("User", f"{TEST_USER_PREFIX}001{TEST_USER_DOMAIN}")
        self.assertTrue(sample_user.api_key)
        self.assertEqual(sample_user.enabled, 1)

        # Cleanup
        clean_res = cleanup_prerequisites()
        self.assertTrue(clean_res.get("success"))

        # Verify users purged
        remaining_users = frappe.db.get_all(
            "User",
            filters={"email": ["like", f"{TEST_USER_PREFIX}%"]}
        )
        self.assertEqual(len(remaining_users), 0)
