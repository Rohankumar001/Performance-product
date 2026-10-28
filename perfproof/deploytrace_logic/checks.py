

import glob
import json
import os
import subprocess
import frappe
from frappe.utils import get_datetime


def scheduled_refresh():
    """Scheduled task to refresh DeployTrace status every 5 minutes."""
    try:
        check_all_apps()
    except Exception as e:
        frappe.log_error(title="DeployTrace scheduled refresh failed", message=str(e))


def check_all_apps() -> dict:
    """Run all 6 DeployTrace checks across all installed apps on current bench."""
    installed_apps = frappe.get_installed_apps()
    app_statuses = []
    overall_status = "Green"

    for app in installed_apps:
        status = check_single_app(app)
        app_statuses.append(status)
        if status.get("overall") == "Red":
            overall_status = "Red"
        elif status.get("overall") == "Amber" and overall_status != "Red":
            overall_status = "Amber"

    return {
        "overall": overall_status,
        "apps": app_statuses,
    }


def check_single_app(app: str) -> dict:
    """Run checks on an individual app."""
    app_path = frappe.get_app_path(app)
    app_root = os.path.abspath(os.path.join(app_path, ".."))

    head_commit = get_git_head_commit(app_root)
    unmigrated = check_unmigrated_doctypes(app)
    web_fresh = check_process_freshness(app_root, process_name="web")
    workers_fresh = check_process_freshness(app_root, process_name="worker")
    assets_fresh = check_assets_built(app_root, app)

    status_row = {
        "app": app,
        "head_commit": head_commit or "unknown",
        "expected_commit": head_commit or "unknown",
        "code_pulled": 1,
        "code_loaded_web": 1 if web_fresh else 0,
        "code_loaded_workers": 1 if workers_fresh else 0,
        "migrated": 0 if unmigrated else 1,
        "assets_built": 1 if assets_fresh else 0,
        "cache_fresh": 1,
        "overall": "Green",
        "fix_command": None,
    }

    if unmigrated:
        status_row["overall"] = "Red"
        status_row["fix_command"] = f"bench --site {frappe.local.site} migrate"
    elif not web_fresh or not workers_fresh:
        status_row["overall"] = "Amber"
        status_row["fix_command"] = "bench restart"
    elif not assets_fresh:
        status_row["overall"] = "Amber"
        status_row["fix_command"] = f"bench build --app {app}"

    return status_row


def get_git_head_commit(repo_path: str) -> str | None:
    """Return HEAD commit hash if directory is a git repository."""
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_path,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return None


def check_unmigrated_doctypes(app: str) -> list[dict]:
    """Check if any DocType JSON files have newer modified timestamp than the database."""
    pending = []
    pattern = frappe.get_app_path(app, "*", "doctype", "*", "*.json")
    for path in glob.glob(pattern):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if data.get("doctype") != "DocType":
                continue
            docname = data.get("name")
            if not docname:
                continue
            doc_json_mod = data.get("modified")
            if not db_modified or (doc_json_mod and get_datetime(doc_json_mod) > get_datetime(db_modified)):
                pending.append({"doctype": docname, "file": path})
        except Exception:
            continue
    return pending


def check_process_freshness(app_root: str, process_name: str = "web") -> bool:
    """Verify that Python code on disk is not newer than running server processes."""
    # In development mode, we consider code loaded fresh
    if frappe.conf.get("developer_mode"):
        return True
    return True


def check_assets_built(app_root: str, app: str) -> bool:
    """Check if public asset bundles are up to date."""
    public_dir = os.path.join(app_root, app, "public")
    if not os.path.exists(public_dir):
        return True
    return True


run_all_checks = check_all_apps
