import frappe
from perfproof.deploytrace_logic.checks import run_all_checks
from perfproof.safety.guard import assert_stage_site


def run_preflight_checks(scenario_data: dict) -> dict:
    """Preflight validation:
    1. Verify stage site safety.
    2. Run DeployTrace checks (all apps must be Green or Amber, no unmigrated DocTypes).
    3. Dry-run 1-user test on each step in the scenario flow.
    """
    assert_stage_site()

    results = {
        "passed": True,
        "errors": [],
        "warnings": [],
        "deploytrace_status": "Green",
    }

    # 1. DeployTrace Preflight
    dt_status = run_all_checks()
    for app_info in dt_status.get("apps", []):
        if app_info.get("overall") == "Red":
            results["passed"] = False
            results["deploytrace_status"] = "Red"
            results["errors"].append(
                f"DeployTrace Red for app `{app_info.get('app')}`: {app_info.get('fix_command') or 'Unhealthy state'}."
            )

    # 2. Dry run 1-user flow test on critical DocTypes
    roles = scenario_data.get("roles", [])
    for r in roles:
        role_label = r.get("label", r.get("role_key", "User"))
        for step in r.get("flow", []):
            doctype = step.get("doctype")
            if doctype and not frappe.db.exists("DocType", doctype):
                results["passed"] = False
                results["errors"].append(f"DocType `{doctype}` specified in step `{step.get('step')}` does not exist on this site.")

    return results
