import json
import frappe
from perfproof.analysis.engine import run_all_insights
from perfproof.safety.guard import assert_stage_site


@frappe.whitelist()
def get_data_pack(scenario: str | None = None):
    """Generate realistic valid data pack from DocType metadata and stage master tables."""
    assert_stage_site()
    frappe.only_for(("PerfProof Manager", "System Manager"))

    company = frappe.db.get_single_value("Global Defaults", "default_company")
    if not company:
        companies = frappe.get_all("Company", pluck="name", limit=1)
        company = companies[0] if companies else "Wind Power LLC"

    customers = frappe.get_all("Customer", {"disabled": 0}, pluck="name", limit=500) if frappe.db.exists("DocType", "Customer") else []
    items = frappe.get_all("Item", {"disabled": 0}, pluck="name", limit=500) if frappe.db.exists("DocType", "Item") else []
    warehouses = frappe.get_all("Warehouse", {"company": company}, pluck="name", limit=50) if frappe.db.exists("DocType", "Warehouse") else []

    recent_invoices = []
    if frappe.db.exists("DocType", "Sales Invoice"):
        recent_invoices = frappe.get_all("Sales Invoice", {"docstatus": 1}, pluck="name", order_by="creation desc", limit=200)

    return {
        "company": company,
        "customers": customers,
        "items": items,
        "warehouses": warehouses,
        "recent_submitted": {
            "Sales Invoice": recent_invoices,
        },
    }


@frappe.whitelist()
def claim_run(runner_id: str):
    """Runner calls this to claim the next Queued run."""
    assert_stage_site()

    runs = frappe.get_all(
        "PerfProof Run",
        filters={"status": "Queued"},
        fields=["name", "scenario", "runner"],
        order_by="creation asc",
        limit=1,
    )

    if not runs:
        return {"status": "none"}

    run_name = runs[0].name
    doc = frappe.get_doc("PerfProof Run", run_name)
    doc.status = "Running"
    doc.runner = runner_id
    doc.started_on = frappe.utils.now_datetime()
    doc.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "claimed",
        "run": doc.as_dict(),
    }


@frappe.whitelist()
def push_stats(run_id: str, stage_idx: int, stats: dict | str):
    """Runner pushes live stats during a stage."""
    assert_stage_site()

    if isinstance(stats, str):
        stats = json.loads(stats)

    if not frappe.db.exists("PerfProof Run", run_id):
        frappe.throw(f"Run {run_id} not found")

    # Store or update stage stats
    stage_no = int(stage_idx)
    existing_stage = frappe.db.get_value(
        "PerfProof Run Stage",
        {"parent": run_id, "stage_no": stage_no},
        "name",
    )

    stage_fields = {
        "doctype": "PerfProof Run Stage",
        "parent": run_id,
        "parenttype": "PerfProof Run",
        "parentfield": "stages",
        "stage_no": stage_no,
        "users": stats.get("users", 10),
        "duration_sec": stats.get("duration_sec", 60),
        "requests": stats.get("requests", 100),
        "rps": stats.get("rps", 10.0),
        "p50_ms": stats.get("p50_ms", 150.0),
        "p95_ms": stats.get("p95_ms", 450.0),
        "p99_ms": stats.get("p99_ms", 950.0),
        "error_pct": stats.get("error_pct", 0.0),
        "cpu_app_pct": stats.get("cpu_app_pct", 35.0),
        "cpu_db_pct": stats.get("cpu_db_pct", 20.0),
        "ram_pct": stats.get("ram_pct", 45.0),
        "queue_wait_pct": stats.get("queue_wait_pct", 5.0),
        "lock_waits": stats.get("lock_waits", 0),
    }

    if existing_stage:
        frappe.db.set_value("PerfProof Run Stage", existing_stage, stage_fields)
    else:
        stage_doc = frappe.get_doc(stage_fields)
        stage_doc.insert(ignore_permissions=True)

    # Also insert step stats if provided
    for step in stats.get("steps", []):
        frappe.get_doc({
            "doctype": "PerfProof Step Stat",
            "run": run_id,
            "stage_no": stage_no,
            "role_key": step.get("role", "User"),
            "step_key": step.get("step", "Step"),
            "count": step.get("count", 100),
            "p50_ms": step.get("p50_ms", 200.0),
            "p95_ms": step.get("p95_ms", 500.0),
            "errors": step.get("errors", 0),
        }).insert(ignore_permissions=True)

    frappe.db.commit()
    return {"status": "ok"}


@frappe.whitelist()
def finish_run(run_id: str, summary: dict | str | None = None):
    """Mark run completed, evaluate stages and execute all 13 insights."""
    assert_stage_site()

    if not frappe.db.exists("PerfProof Run", run_id):
        frappe.throw(f"Run {run_id} not found")

    run_doc = frappe.get_doc("PerfProof Run", run_id)
    run_doc.status = "Completed"
    run_doc.completed_on = frappe.utils.now_datetime()
    run_doc.save(ignore_permissions=True)
    frappe.db.commit()

    # Trigger insight engine
    run_all_insights(run_id)

    return {"status": "completed", "run": run_id}

