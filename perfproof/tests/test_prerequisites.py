import unittest
import frappe
from perfproof.api.prerequisites import (
    check_prerequisites,
    provision_prerequisites,
    cleanup_prerequisites,
    TEST_USER_PREFIX,
    TEST_USER_DOMAIN,
    TEST_CUSTOMER_PREFIX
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
        res = check_prerequisites(scenario="Sales Order", target_users=50, target_customers=10, target_items=5)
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
        prov_res = provision_prerequisites(scenario="Sales Order", target_users=5, target_customers=3, target_items=2)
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

    def test_customer_address_and_phone_provisioning(self):
        """Test provisioning customers with address and phone number details."""
        prov_res = provision_prerequisites(
            scenario="Sales Order",
            target_users=2,
            target_customers=3,
            target_items=2,
            create_address=1,
            create_phone=1
        )
        self.assertTrue(prov_res.get("success"))
        self.assertGreaterEqual(prov_res["created_counts"]["customers"], 2)
        self.assertGreaterEqual(prov_res["created_counts"]["addresses"], 2)
        self.assertGreaterEqual(prov_res["created_counts"]["contacts"], 2)

        # Check check_prerequisites acknowledges customer readiness
        chk = check_prerequisites(scenario="Sales Order", target_users=2, target_customers=3, target_items=2)
        cust_check = next(c for c in chk["checks"] if c["id"] == "customers")
        self.assertEqual(cust_check["status"], "ready")

        # Cleanup
        clean_res = cleanup_prerequisites()
        self.assertTrue(clean_res.get("success"))

    def test_prompt_parsing(self):
        """Test natural language parsing with user-specified typos and entities."""
        from perfproof.api.prerequisites import parse_prerequisites_prompt

        prompt = "i want 30 customer detail along with the address and phone nummber to be set for those customer"
        parsed = parse_prerequisites_prompt(prompt)
        self.assertEqual(parsed["target_customers"], 30)
        self.assertTrue(parsed["require_address"])
        self.assertTrue(parsed["require_phone"])

    def test_validate_and_provision_endpoint(self):
        """Test unified validate_and_provision end-to-end execution."""
        from perfproof.api.prerequisites import validate_and_provision

        prompt = "i want 5 customer detail along with the address and phone nummber to be set for those customer"
        res = validate_and_provision(target_users=2, target_customers=5, target_items=2, prompt=prompt)
        self.assertTrue(res.get("success"))
        self.assertTrue(res["refreshed_check"]["all_ready"])
        self.assertGreaterEqual(len(res["refreshed_check"]["sample_customers"]), 1)
        self.assertTrue(res["refreshed_check"]["sample_customers"][0]["phone"])

        # Second call should recognize already_ready
        res2 = validate_and_provision(target_users=2, target_customers=5, target_items=2, prompt=prompt)
        self.assertTrue(res2["was_already_ready"])

        # Cleanup
        cleanup_prerequisites()
