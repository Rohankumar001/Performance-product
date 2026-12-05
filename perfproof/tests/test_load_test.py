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

    def test_vabt_suite_execution(self):
        """Test that VABT functional suite runs against local bench with 100% pass rate."""
        from perfproof.load_test.vabt_runner import run_vabt_suite
        res = run_vabt_suite("Local Bench (pp.localhost)")
        self.assertEqual(res["total_tests"], 5)
        self.assertEqual(res["passed"], 5)
        self.assertEqual(res["failed"], 0)
        self.assertEqual(res["success_rate_pct"], 100.0)

    def test_api_discovery_catalogue(self):
        """Test automatic DocType and API discovery catalogue."""
        from perfproof.load_test.api_discovery import get_api_catalogue
        catalogue = get_api_catalogue("Local Bench (pp.localhost)")
        self.assertGreater(catalogue["doctypes_count"], 5)
        self.assertGreater(catalogue["endpoints_count"], 3)
        dt_names = [d["name"] for d in catalogue["doctypes"]]
        self.assertIn("Sales Order", dt_names)
        self.assertIn("Customer", dt_names)
        self.assertIn("Item", dt_names)

    def test_export_csv_and_html(self):
        """Test exporting run aggregate reports to CSV and standalone HTML."""
        from perfproof.load_test.exporter import ResultExporter
        sample_data = {
            "run_id": "RUN-TEST-001",
            "title": "Sample Report",
            "status": "Completed",
            "aggregate_report": [
                {
                    "label": "Auth Ping",
                    "samples": 10,
                    "average_ms": 25.4,
                    "median_ms": 24.0,
                    "p90_ms": 30.0,
                    "p95_ms": 32.0,
                    "p99_ms": 35.0,
                    "min_ms": 20.0,
                    "max_ms": 35.0,
                    "error_pct": 0.0,
                    "throughput_rps": 5.2,
                    "received_kb_sec": 0.15,
                }
            ],
            "totals": {
                "samples": 10,
                "average_ms": 25.4,
                "median_ms": 24.0,
                "p90_ms": 30.0,
                "p95_ms": 32.0,
                "p99_ms": 35.0,
                "min_ms": 20.0,
                "max_ms": 35.0,
                "error_pct": 0.0,
                "throughput_rps": 5.2,
                "received_kb_sec": 0.15,
            },
        }

        csv_text = ResultExporter.to_csv(sample_data)
        self.assertIn("Label,Samples,Average (ms)", csv_text)
        self.assertIn("Auth Ping,10,25.4", csv_text)
        self.assertIn("TOTAL,10,25.4", csv_text)

        html_text = ResultExporter.to_html(sample_data)
        self.assertIn("Apache JMeter Aggregate Report", html_text)
        self.assertIn("Auth Ping", html_text)
        self.assertIn("RUN-TEST-001", html_text)

    def test_ai_plan_generator(self):
        """Test AI & LLM natural language test plan generation."""
        from perfproof.api.load_test import generate_ai_plan
        plan = generate_ai_plan("Simulate 25 virtual users creating Sales Orders with 1.5s think time")
        self.assertIn("25 Users", plan["title"])
        self.assertEqual(plan["thread_group"]["virtual_users"], 25)
        self.assertEqual(plan["thread_group"]["think_time_sec"], 1.5)
        self.assertTrue(len(plan["samplers"]) >= 3)
        # Check that dynamic extraction is synthesized
        has_post = any(s["method"] == "POST" and "sales_order_id" in s.get("variable_name", "") for s in plan["samplers"])
        self.assertTrue(has_post)

    def test_ai_plan_generator_dynamic_doctype_payload(self):
        """Test AI understanding arbitrary prompt, fetching DocType API and valid payloads."""
        import json
        from perfproof.api.load_test import generate_ai_plan
        
        # Test Purchase Order with child items
        po_plan = generate_ai_plan("Create a Purchase Order with supplier Acme and 4 items")
        self.assertEqual(po_plan["introspected_doctype"], "Purchase Order")
        self.assertEqual(po_plan["introspected_endpoint"], "/api/resource/Purchase Order")
        self.assertIn("supplier", po_plan["introspected_mandatory_fields"])
        self.assertIn("items", po_plan["introspected_mandatory_fields"])
        self.assertEqual(po_plan["correlation_variable"], "purchase_order_id")
        
        # Verify synthesized payload has items child table
        po_sampler = next(s for s in po_plan["samplers"] if s["method"] == "POST")
        payload = json.loads(po_sampler["payload"])
        self.assertIn("company", payload)
        self.assertIn("supplier", payload)
        self.assertIn("items", payload)
        self.assertTrue(len(payload["items"]) >= 1)
        self.assertTrue(payload["items"][0]["item_code"])
        self.assertEqual(payload["items"][0]["qty"], 4.0)

        # Test Lead creation
        lead_plan = generate_ai_plan("Simulate 15 users creating Leads with 2s think time")
        self.assertEqual(lead_plan["introspected_doctype"], "Lead")
        self.assertEqual(lead_plan["introspected_endpoint"], "/api/resource/Lead")
        lead_sampler = next(s for s in lead_plan["samplers"] if s["method"] == "POST")
        lead_payload = json.loads(lead_sampler["payload"])
        self.assertIn("lead_name", lead_payload)


    def test_ai_diagnostics(self):
        """Test AI diagnostic evaluation of JMeter aggregate telemetry."""
        from perfproof.load_test.ai_diagnostics import analyze_run_performance
        telemetry = {
            "totals": {
                "samples": 100,
                "average_ms": 320.0,
                "p95_ms": 480.0,
                "error_pct": 0.0,
                "throughput_rps": 22.5,
            },
            "resources": {
                "cpu_pct": 35.0,
                "ram_pct": 42.0,
                "active_db_connections": 4,
            },
            "aggregate_report": [
                {"label": "Auth Ping", "p95_ms": 120.0},
                {"label": "Sales Order Insert", "p95_ms": 480.0},
            ],
        }
        res = analyze_run_performance(telemetry)
        self.assertEqual(res["verdict"], "HEALTHY")
        self.assertIn("Sales Order Insert", res["summary"])
        self.assertTrue(len(res["findings"]) > 0)
        self.assertTrue(len(res["recommendations"]) > 0)

    def test_jmeter_percentile_jtl_and_jsonpath_array(self):
        """Verify JMeter-style percentile interpolation, array JSONPath, and JTL export."""
        import time
        from perfproof.load_test.exporter import ResultExporter

        mgr = LoadTestExecutionManager({
            "title": "Percentile & JTL Check",
            "thread_group": {"virtual_users": 1, "ramp_up_sec": 0, "duration_sec": 5, "iterations": 1},
            "samplers": [],
        })
        t0 = time.time() - 1.0
        mgr.start_time = t0
        mgr.end_time = t0 + 1.0
        mgr.samples = [
            {
                "label": "Create Item",
                "sampler_name": "Create Item",
                "method": "POST",
                "url": "http://pp.localhost:8004/api/resource/Item",
                "status_code": 200,
                "latency_ms": 10.0,
                "success": True,
                "error_msg": "",
                "bytes_received": 256,
                "vu_id": 1,
                "active_vus": 1,
                "start_ts": t0,
                "end_ts": t0 + 0.01,
                "request_payload": '{"item_code":"A"}',
            },
            {
                "label": "Create Item",
                "sampler_name": "Create Item",
                "method": "POST",
                "url": "http://pp.localhost:8004/api/resource/Item",
                "status_code": 200,
                "latency_ms": 100.0,
                "success": True,
                "error_msg": "",
                "bytes_received": 256,
                "vu_id": 1,
                "active_vus": 1,
                "start_ts": t0 + 0.5,
                "end_ts": t0 + 1.0,
                "request_payload": '{"item_code":"B"}',
            },
        ]

        rep = mgr.generate_aggregate_report()
        row = rep["aggregate_table"][0]
        self.assertEqual(row["median_ms"], 55.0)
        self.assertEqual(row["p90_ms"], 91.0)
        self.assertEqual(row["p95_ms"], 95.5)
        self.assertEqual(row["throughput_rps"], 2.0)

        # Array index extraction
        extracted = mgr._extract_json_path({"data": [{"name": "SO-001"}, {"name": "SO-002"}]}, "data[1].name")
        self.assertEqual(extracted, "SO-002")

        # JTL export format
        jtl = ResultExporter.to_jtl({"max_vus": 1, "view_results_tree": mgr.samples})
        self.assertIn("timeStamp,elapsed,label,responseCode", jtl)
        self.assertIn("Create Item,200,OK,Thread Group 1-1,text,true", jtl)


