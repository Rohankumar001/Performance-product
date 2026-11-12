"""Frappe API methods for JMeter-style Load Testing."""

import json
from datetime import datetime
import frappe
from frappe import _
from perfproof.load_test.templates import TEMPLATES
from perfproof.load_test.runner import LoadTestExecutionManager

# Active in-memory runners
ACTIVE_RUNNERS = {}


@frappe.whitelist()
def get_templates():
    """Return pre-configured ERPNext and Frappe load testing templates."""
    return TEMPLATES


@frappe.whitelist()
def list_plans():
    """List saved test plans from PerfProof Scenario doctype."""
    scenarios = frappe.get_all(
        "PerfProof Scenario",
        fields=["name", "title", "load_profile", "steps_users", "stage_duration_sec", "modified"],
        order_by="modified desc",
    )
    return scenarios


@frappe.whitelist()
def save_plan(plan_data: str | dict):
    """Save or update a test plan."""
    if isinstance(plan_data, str):
        plan_data = json.loads(plan_data)

    title = plan_data.get("title", "Custom Test Plan")
    thread_group = plan_data.get("thread_group", {})
    existing = frappe.get_all("PerfProof Scenario", filters={"title": title}, limit=1)

    if existing:
        doc = frappe.get_doc("PerfProof Scenario", existing[0].name)
        doc.load_profile = thread_group.get("concurrency_profile", "Stepped")
        doc.steps_users = str(thread_group.get("virtual_users", 10))
        doc.stage_duration_sec = int(thread_group.get("duration_sec", 30))
        doc.scenario_json = json.dumps(plan_data)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc({
            "doctype": "PerfProof Scenario",
            "title": title,
            "load_profile": thread_group.get("concurrency_profile", "Stepped"),
            "steps_users": str(thread_group.get("virtual_users", 10)),
            "stage_duration_sec": int(thread_group.get("duration_sec", 30)),
            "scenario_json": json.dumps(plan_data),
            "validated": 1,
        })
        doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name, "status": "Saved"}


@frappe.whitelist()
def start_load_test(plan_data: str | dict):
    """Launch a concurrent load test."""
    if isinstance(plan_data, str):
        plan_data = json.loads(plan_data)

    manager = LoadTestExecutionManager(plan_data)
    run_id = manager.start_background()
    ACTIVE_RUNNERS[run_id] = manager

    return {
        "run_id": run_id,
        "status": "Running",
        "title": manager.title,
        "virtual_users": manager.virtual_users,
    }


@frappe.whitelist()
def get_run_status(run_id: str):
    """Fetch real-time telemetry, JMeter aggregate report, and view results tree."""
    cached = frappe.cache().get_value(f"perfproof_load_test_{run_id}")
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass

    # Check database if run has completed and cache expired
    if frappe.db.exists("PerfProof Run", run_id):
        doc = frappe.get_doc("PerfProof Run", run_id)
        summary = json.loads(doc.summary_json or "{}")
        return {
            "run_id": doc.name,
            "status": doc.status,
            "total_samples": sum(s.get("samples", 0) for s in summary.get("aggregate_report", [])),
            "aggregate_report": summary.get("aggregate_report", []),
            "totals": summary.get("totals", {}),
            "resources": summary.get("resources", {}),
            "view_results_tree": [],
        }

    return {"status": "Unknown", "run_id": run_id, "aggregate_report": [], "totals": {}}


@frappe.whitelist()
def stop_load_test(run_id: str):
    """Abort a running load test safely."""
    manager = ACTIVE_RUNNERS.get(run_id)
    if manager:
        manager.stop()
        return {"status": "Stopping", "run_id": run_id}
    return {"status": "Not Found", "run_id": run_id}


@frappe.whitelist()
def run_vabt_suite(connection_name: str = "Local Bench (pp.localhost)"):
    """Execute complete VABT functional, business rules, and boundary tests."""
    from perfproof.load_test.vabt_runner import VABTRunner
    runner = VABTRunner(connection_name)
    return runner.run_all_validation_tests()


@frappe.whitelist()
def get_api_catalogue(connection_name: str = "Local Bench (pp.localhost)"):
    """Retrieve discovered DocTypes and REST API endpoints."""
    from perfproof.load_test.api_discovery import APIDiscoveryEngine
    engine = APIDiscoveryEngine(connection_name)
    return engine.discover_all()


@frappe.whitelist()
def export_run_csv(run_id: str):
    """Return CSV formatted string of run aggregate report."""
    from perfproof.load_test.exporter import ResultExporter
    cached = frappe.cache().get_value(f"perfproof_load_test_{run_id}")
    data = json.loads(cached) if cached else {}
    return ResultExporter.to_csv(data)


@frappe.whitelist()
def export_run_html(run_id: str):
    """Return standalone HTML dashboard."""
    from perfproof.load_test.exporter import ResultExporter
    cached = frappe.cache().get_value(f"perfproof_load_test_{run_id}")
    data = json.loads(cached) if cached else {}
    return ResultExporter.to_html(data)


@frappe.whitelist()
def generate_ai_plan(prompt: str):
    """Generate JMeter-compatible load test plan using natural language requirements."""
    from perfproof.load_test.ai_builder import generate_ai_test_plan
    return generate_ai_test_plan(prompt)


@frappe.whitelist()
def get_ai_diagnostics(run_id: str):
    """Perform post-run bottleneck analysis and root-cause diagnostics."""
    from perfproof.load_test.ai_diagnostics import analyze_run_performance
    cached = frappe.cache().get_value(f"perfproof_load_test_{run_id}")
    if cached:
        try:
            telemetry = json.loads(cached)
            return analyze_run_performance(telemetry)
        except Exception:
            pass

    if frappe.db.exists("PerfProof Run", run_id):
        doc = frappe.get_doc("PerfProof Run", run_id)
        summary = json.loads(doc.summary_json or "{}")
        return analyze_run_performance(summary)

    return {
        "verdict": "UNKNOWN",
        "summary": f"No telemetry data found for run {run_id}.",
        "findings": [],
        "recommendations": ["Execute a load test to generate telemetry for diagnostic analysis."],
        "safe_capacity_users": 0,
    }


# ==========================================
# 1. Distributed Worker Fleet Endpoints
# ==========================================

@frappe.whitelist(allow_guest=True)
def get_worker_nodes():
    """List all registered distributed worker nodes with current status."""
    from perfproof.load_test.distributed_nodes import get_worker_nodes as _get_nodes
    return _get_nodes()


@frappe.whitelist(allow_guest=True)
def save_worker_nodes(nodes: str | list):
    """Update distributed worker nodes configuration."""
    from perfproof.load_test.distributed_nodes import save_worker_nodes as _save_nodes
    if isinstance(nodes, str):
        nodes = json.loads(nodes)
    return _save_nodes(nodes)


@frappe.whitelist(allow_guest=True)
def ping_worker_node(node_id: str):
    """Ping a distributed worker node and measure latency."""
    from perfproof.load_test.distributed_nodes import ping_worker_node as _ping_node
    return _ping_node(node_id)


# ==========================================
# 2. MariaDB Slow Query Explainer Endpoints
# ==========================================

@frappe.whitelist(allow_guest=True)
def get_slow_queries(run_id: str = None):
    """Retrieve slow queries with live MariaDB EXPLAIN plans and index recommendations."""
    from perfproof.load_test.query_explainer import get_slow_queries_report
    return get_slow_queries_report(run_id)


@frappe.whitelist(allow_guest=True)
def explain_query(sql: str):
    """Execute live MariaDB EXPLAIN on an arbitrary SQL query."""
    from perfproof.load_test.query_explainer import explain_query_live
    return explain_query_live(sql)


# ==========================================
# 3. Executive Sign-Off Report & PDF Endpoints
# ==========================================

@frappe.whitelist(allow_guest=True)
def get_executive_report(run_id: str = None):
    """Retrieve comprehensive Go-Live Executive Sign-Off Report data."""
    from perfproof.load_test.executive_report import get_executive_report_data
    return get_executive_report_data(run_id)


@frappe.whitelist(allow_guest=True)
def download_executive_pdf(run_id: str = None):
    """Generate and download the official Go-Live Readiness Certificate PDF."""
    from perfproof.load_test.executive_report import generate_executive_pdf
    pdf_bytes = generate_executive_pdf(run_id)
    frappe.local.response.filename = f"PerfProof_GoLive_Certificate_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    frappe.local.response.filecontent = pdf_bytes
    frappe.local.response.type = "download"




