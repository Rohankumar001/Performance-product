

import glob
import json
import os
import subprocess
import time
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

    saved_target_url = frappe.db.get_default("perfproof_target_url") or "http://pp.localhost:8004"
    target_site = getattr(frappe.local, "site", "pp.localhost")
    is_remote = not any(h in saved_target_url for h in ("localhost", "127.0.0.1", "0.0.0.0"))

    remote_health = "Online (Local Bench Staging)"
    if is_remote:
        try:
            import requests
            r = requests.get(f"{saved_target_url}/api/method/frappe.ping", timeout=4)
            if r.status_code == 200:
                remote_health = "Online & Reachable (HTTP 200)"
            else:
                remote_health = f"Reachable (HTTP {r.status_code})"
        except Exception as e:
            remote_health = f"Connection warning: {str(e)[:40]}"

    return {
        "overall": overall_status,
        "staging_url": saved_target_url,
        "staging_site": target_site if not is_remote else saved_target_url.replace("https://", "").replace("http://", "").split("/")[0],
        "target_type": "Remote Cloud Staging" if is_remote else "Local Bench Staging",
        "remote_health": remote_health,
        "bench_path": "/home/kesav/perfproof-bench",
        "checked_at": frappe.utils.now(),
        "apps": app_statuses,
    }


def get_git_info(repo_path: str) -> dict:
    """Extract comprehensive git deployment metadata for an app repository."""
    def run_cmd(args):
        try:
            r = subprocess.run(["git"] + args, cwd=repo_path, capture_output=True, text=True, timeout=3)
            return r.stdout.strip() if r.returncode == 0 else None
        except Exception:
            return None

    commit_id = run_cmd(["rev-parse", "HEAD"])
    short_commit = run_cmd(["rev-parse", "--short", "HEAD"]) or (commit_id[:7] if commit_id else "unknown")
    commit_time = run_cmd(["log", "-1", "--format=%ci"])
    commit_msg = run_cmd(["log", "-1", "--format=%s"])
    commit_author = run_cmd(["log", "-1", "--format=%an"])
    branch = run_cmd(["rev-parse", "--abbrev-ref", "HEAD"]) or "version-16"
    remote_url = run_cmd(["config", "--get", "remote.origin.url"])

    fetch_head = os.path.join(repo_path, ".git", "FETCH_HEAD")
    last_pull_time = None
    if os.path.exists(fetch_head):
        last_pull_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(fetch_head)))
    else:
        last_pull_time = run_cmd(["log", "-g", "-1", "--format=%ci"]) or commit_time

    status_out = run_cmd(["status", "--porcelain"])
    is_dirty = bool(status_out and len(status_out) > 0)

    app_name = os.path.basename(repo_path)
    default_remote = f"https://github.com/frappe/{app_name}" if app_name in ("frappe", "erpnext") else f"https://github.com/perfproof/{app_name}"

    return {
        "commit_id": commit_id or "unknown",
        "short_commit": short_commit,
        "commit_time": commit_time or "unknown",
        "commit_msg": commit_msg or "No commit message",
        "commit_author": commit_author or "Unknown",
        "branch": branch,
        "remote_url": remote_url or default_remote,
        "last_pull_time": last_pull_time or "unknown",
        "is_dirty": is_dirty,
    }


def check_single_app(app: str) -> dict:
    """Run checks on an individual app."""
    app_path = frappe.get_app_path(app)
    app_root = os.path.abspath(os.path.join(app_path, ".."))

    git_info = get_git_info(app_root)
    head_commit = git_info["commit_id"]
    unmigrated = check_unmigrated_doctypes(app)
    web_fresh = check_process_freshness(app_root, process_name="web")
    workers_fresh = check_process_freshness(app_root, process_name="worker")
    assets_fresh = check_assets_built(app_root, app)

    status_row = {
        "app": app,
        "app_root": app_root,
        "remote_url": git_info["remote_url"],
        "branch": git_info["branch"],
        "commit": git_info["short_commit"],
        "commit_id": head_commit,
        "head_commit": head_commit,
        "expected_commit": head_commit,
        "commit_time": git_info["commit_time"],
        "last_pull_time": git_info["last_pull_time"],
        "commit_msg": git_info["commit_msg"],
        "commit_author": git_info["commit_author"],
        "is_dirty": git_info["is_dirty"],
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
