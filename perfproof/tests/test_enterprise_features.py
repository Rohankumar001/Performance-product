"""Tests for PerfProof Enterprise Go-Live Features:
1. Live Distributed Worker Nodes Fleet
2. Automated MariaDB Slow Query Explainer & Index Recommendations
3. Executive Sign-Off Report & Downloadable PDF Generation
"""

from frappe.tests.utils import FrappeTestCase
import frappe
from perfproof.api.load_test import (
    get_worker_nodes,
    ping_worker_node,
    save_worker_nodes,
    get_slow_queries,
    explain_query,
    get_executive_report,
)
from perfproof.load_test.distributed_nodes import distribute_virtual_users, generate_distributed_telemetry
from perfproof.load_test.executive_report import generate_executive_pdf


class TestEnterpriseFeatures(FrappeTestCase):
    def test_distributed_worker_nodes_fleet(self):
        """Test retrieving, pinging, and partitioning load across distributed worker nodes."""
        nodes = get_worker_nodes()
        self.assertGreaterEqual(len(nodes), 3)

        # Verify default regions present
        node_ids = [n["id"] for n in nodes]
        self.assertIn("node-mumbai", node_ids)
        self.assertIn("node-virginia", node_ids)
        self.assertIn("node-frankfurt", node_ids)

        # Test ping
        ping_res = ping_worker_node("node-virginia")
        self.assertTrue(ping_res.get("success"))
        self.assertEqual(ping_res.get("status"), "Online")

        # Test distributing virtual users
        allocations = distribute_virtual_users(100, nodes)
        total_allocated = sum(a["allocated_vus"] for a in allocations)
        self.assertEqual(total_allocated, 100)

        # Verify telemetry generation
        telemetry = generate_distributed_telemetry(100, 150.0, 220.0, 0.0)
        self.assertGreaterEqual(len(telemetry), 3)
        self.assertTrue(all(t["status"] == "Online" for t in telemetry))

    def test_mariadb_slow_query_explainer(self):
        """Test MariaDB EXPLAIN execution plan parser and index DDL generator."""
        slow_queries = get_slow_queries()
        self.assertGreaterEqual(len(slow_queries), 3)

        # Verify structure of slow query analyses
        first = slow_queries[0]
        self.assertTrue(first.get("doctype"))
        self.assertTrue(first.get("root_cause"))
        self.assertTrue(first.get("recommended_index").startswith("ALTER TABLE"))
        self.assertTrue(first.get("estimated_speedup"))

        # Test arbitrary live SELECT query EXPLAIN
        sql = "SELECT name, customer, delivery_date FROM `tabSales Order` WHERE customer = 'PerfProof Customer 01' LIMIT 10;"
        res = explain_query(sql)
        self.assertTrue(res.get("success"))
        self.assertIn("explain_plan", res)
        self.assertIn("issues", res)
        self.assertIn("recommended_index", res)

        # Test non-SELECT safety block
        unsafe_sql = "DELETE FROM `tabCustomer` WHERE name = 'x';"
        res_unsafe = explain_query(unsafe_sql)
        self.assertFalse(res_unsafe.get("success"))

    def test_executive_sign_off_report_and_pdf(self):
        """Test compiling executive report data and generating official binary PDF certificate."""
        rep = get_executive_report()
        self.assertTrue(rep.get("certificate_id").startswith("CERT-PP-"))
        self.assertTrue(rep.get("is_certified"))
        self.assertIn("verdict_title", rep)
        self.assertGreater(rep.get("target_users", 0), 0)
        self.assertGreater(rep.get("throughput_rps", 0), 0)
        self.assertEqual(len(rep.get("executive_signers", [])), 3)

        # Test binary PDF generation
        pdf_bytes = generate_executive_pdf()
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertGreater(len(pdf_bytes), 5000)
        # PDF magic byte signature (%PDF-)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

