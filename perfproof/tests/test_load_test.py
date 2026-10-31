import unittest
import frappe
from perfproof.api.load_test import (
    get_templates,
    save_plan,
    list_plans,
    start_load_test,
    get_run_status,
)
from perfproof.load_test.runner import LoadTestExecutionManager


class TestJMeterLoadTest(unittest.TestCase):
    def test_templates_available(self):
        """Test that prebuilt ERPNext JMeter test templates are structured correctly."""
        tpls = get_templates()
        self.assertTrue(len(tpls) >= 3)
        so_tpl = next((t for t in tpls if t["id"] == "sales_order_flow"), None)
        self.assertIsNotNone(so_tpl)
        self.assertIn("thread_group", so_tpl)
        self.assertIn("samplers", so_tpl)
        self.assertEqual(so_tpl["thread_group"]["virtual_users"], 20)
        self.assertTrue(len(so_tpl["samplers"]) >= 3)

    def test_save_and_list_plans(self):
        """Test saving a test plan into PerfProof Scenario."""
        plan_title = "Unit Test Scenario Plan"
        plan_data = {
            "title": plan_title,
            "thread_group": {
                "virtual_users": 15,
                "ramp_up_sec": 5,
                "duration_sec": 20,
                "iterations": 2,
                "think_time_sec": 0.5,
                "concurrency_profile": "Stepped",
            },
            "samplers": [
                {
                    "name": "Auth Ping",
                    "method": "GET",
                    "endpoint": "/api/method/frappe.auth.get_logged_user",
                    "expected_status": 200,
                    "max_latency_ms": 1000,
                }
            ],
        }

        save_res = save_plan(plan_data)
        self.assertEqual(save_res.get("status"), "Saved")

        all_plans = list_plans()
        titles = [p["title"] for p in all_plans]
        self.assertIn(plan_title, titles)

    def test_concurrent_execution_and_aggregate_report(self):
        """Test concurrent Virtual Users execution and Apache JMeter Aggregate Report calculation."""
        plan_data = {
            "title": "Unit JMeter Runner Test",
            "connection_name": "Local Bench (pp.localhost)",
            "thread_group": {
                "virtual_users": 3,
                "ramp_up_sec": 0.5,
                "duration_sec": 5,
                "iterations": 1,
                "think_time_sec": 0.1,
                "concurrency_profile": "Constant",
            },
            "samplers": [
                {
                    "name": "Logged User Ping",
                    "method": "GET",
                    "endpoint": "/api/method/frappe.auth.get_logged_user",
                    "expected_status": 200,
                    "max_latency_ms": 10000,
                }
            ],
        }

        # Run synchronously for test verification
        manager = LoadTestExecutionManager(plan_data)
        manager.run()

        report = manager.generate_aggregate_report()
        self.assertIn("aggregate_table", report)
        self.assertIn("totals", report)

        totals = report["totals"]
        self.assertEqual(totals["samples"], 3)  # 3 virtual users * 1 iteration
        self.assertEqual(totals["error_pct"], 0.0)
        self.assertGreater(totals["average_ms"], 0.0)
        self.assertGreater(totals["throughput_rps"], 0.0)

        # Verify samples recorded in View Results Tree
        self.assertEqual(len(manager.samples), 3)
        first_sample = manager.samples[0]
        self.assertEqual(first_sample["status_code"], 200)
        self.assertTrue(first_sample["success"])
        self.assertIn("Administrator", first_sample["response_preview"])
