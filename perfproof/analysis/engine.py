import frappe
from perfproof.analysis import (
    app_health,
    concurrency_sensitivity,
    hook_cost,
    lock_collision,
    missing_index,
    naming_series,
    print_pdf,
    queue_drain,
    query_in_loop,
    repeated_work,
    role_speed,
    row_multiplier,
    worker_wait,
)

ANALYZERS = [
    hook_cost,
    lock_collision,
    concurrency_sensitivity,
    row_multiplier,
    role_speed,
    repeated_work,
    naming_series,
    worker_wait,
    print_pdf,
    queue_drain,
    app_health,
    query_in_loop,
    missing_index,
]


def run_all_insights(run_name: str) -> list[str]:
    """Run all 13 insight analyzers for a completed run and persist PerfProof Findings."""
    created_findings = []

    # 1. Run all 13 analyzers
    for analyzer in ANALYZERS:
        try:
            findings_data = analyzer.analyze(run_name)
            for f in findings_data:
                # Deduplicate if finding with same title and run already exists
                existing = frappe.db.get_value(
                    "PerfProof Finding",
                    {"run": run_name, "title": f["title"]},
                    "name",
                )
                if not existing:
                    doc = frappe.get_doc({
                        "doctype": "PerfProof Finding",
                        **f,
                    })
                    doc.insert(ignore_permissions=True)
                    created_findings.append(doc.name)
        except Exception as e:
            frappe.log_error(f"Error running analyzer {analyzer.__name__}: {str(e)}", "PerfProof Insights")

    # 2. Evaluate Safe Users, Breaking Point, First Failing Resource
    evaluate_run_capacity(run_name)

    frappe.db.commit()
    return created_findings


def evaluate_run_capacity(run_name: str):
    """Determine safe users, breaking point, and first failing resource for a run."""
    stages = frappe.get_all(
        "PerfProof Run Stage",
        filters={"parent": run_name},
        fields=["stage_no", "users", "p95_ms", "error_pct", "cpu_app_pct", "cpu_db_pct", "queue_wait_pct", "lock_waits"],
        order_by="stage_no asc",
    )

    if not stages:
        return

    safe_users = 0
    breaking_point = None
    failing_resource = None

    for st in stages:
        p95 = st.p95_ms or 0
        error = st.error_pct or 0
        cpu_app = st.cpu_app_pct or 0
        cpu_db = st.cpu_db_pct or 0
        q_wait = st.queue_wait_pct or 0
        locks = st.lock_waits or 0

        # Breached SLA conditions: p95 > 2500ms, errors > 1%, CPU > 85%, queue wait > 30%
        breached = False
        reason = None

        if error > 1.0:
            breached = True
            reason = f"Error Rate ({round(error, 1)}%)"
        elif p95 > 2500.0:
            breached = True
            reason = f"Write Latency SLA ({round(p95/1000, 2)}s)"
        elif cpu_app > 85.0:
            breached = True
            reason = f"App Server CPU ({round(cpu_app)}%)"
        elif cpu_db > 80.0:
            breached = True
            reason = f"Database CPU ({round(cpu_db)}%)"
        elif q_wait > 30.0:
            breached = True
            reason = f"Gunicorn Queue Wait ({round(q_wait)}%)"
        elif locks > 50:
            breached = True
            reason = f"Lock Collisions ({locks} events)"

        if not breached:
            safe_users = st.users
        else:
            if breaking_point is None:
                breaking_point = st.users
                failing_resource = reason

    # Update run doc
    if frappe.db.exists("PerfProof Run", run_name):
        run_doc = frappe.get_doc("PerfProof Run", run_name)
        run_doc.peak_users_reached = safe_users
        run_doc.breaking_point_users = breaking_point
        run_doc.first_failing_resource = failing_resource
        run_doc.status = "Completed"
        run_doc.save(ignore_permissions=True)
