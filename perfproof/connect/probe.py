import os
import json
import frappe
from frappe import _
from perfproof.connect.client import TargetClient
from perfproof.connect.local_source import inspect_local_bench
from perfproof.connect.git_source import sync_git_repository


def probe_connection(conn) -> dict:
    """Execute complete connectivity test and source code probe for a PerfProof Connection."""
    site_url = conn.site_url or ""
    api_key = conn.api_key or ""
    api_secret = ""
    if hasattr(conn, "get_password"):
        try:
            api_secret = conn.get_password("api_secret") or getattr(conn, "api_secret", "")
        except Exception:
            api_secret = getattr(conn, "api_secret", "")
    else:
        api_secret = getattr(conn, "api_secret", "")

    mode = conn.mode or "Local"
    env = conn.environment_type or "Local"

    # 1. Safety check
    if env == "Production" and not getattr(conn, "confirmed_test_site", False):
        return {
            "status": "Blocked",
            "error": "This target is marked as Production. Testing is blocked unless explicitly confirmed.",
            "capabilities": [],
            "apps": [],
        }

    # 2. Test HTTP API Connectivity
    client = TargetClient(
        base_url=site_url,
        api_key=api_key,
        api_secret=api_secret,
        verify_ssl=bool(getattr(conn, "verify_ssl", 1)),
        timeout=10,
    )

    logged_user = None
    detected_version = "Unknown"
    installed_apps = []
    api_success = False

    # Try logged user
    try:
        res = client.get("/api/method/frappe.auth.get_logged_user")
        if res.status_code == 200:
            data = res.json()
            logged_user = data.get("message")
            api_success = True
        elif res.status_code == 401 or res.status_code == 403:
            # Try session login if credentials are desk username/password
            if client.authenticate_if_needed():
                res = client.get("/api/method/frappe.auth.get_logged_user")
                if res.status_code == 200:
                    logged_user = res.json().get("message")
                    api_success = True
    except Exception as e:
        return {
            "status": "Failed",
            "error": f"Cannot connect to target URL `{site_url}`: {str(e)}",
            "capabilities": [],
            "apps": [],
        }

    if not api_success:
        return {
            "status": "Failed",
            "error": f"Authentication failed on `{site_url}`. Check your API Key / Username and Secret.",
            "capabilities": [],
            "apps": [],
        }

    # Discover installed apps
    try:
        app_res = client.get("/api/method/frappe.client.get_list", params={"doctype": "Installed Application", "fields": '["app_name"]'})
        if app_res.status_code == 200:
            app_list = app_res.json().get("message", [])
            installed_apps = [a.get("app_name") for a in app_list if isinstance(a, dict) and a.get("app_name")]
    except Exception:
        pass

    # Discover version & installed apps via change_log
    try:
        ver_res = client.get("/api/method/frappe.utils.change_log.get_versions")
        if ver_res.status_code == 200:
            ver_dict = ver_res.json().get("message", {})
            if isinstance(ver_dict, dict) and "frappe" in ver_dict:
                detected_version = f"v{ver_dict['frappe'].get('version', '16')}"
                if not installed_apps:
                    installed_apps = list(ver_dict.keys())
    except Exception:
        pass

    if detected_version == "Unknown":
        detected_version = "Frappe v15/v16"

    # Ensure slowlab is excluded from detected apps
    installed_apps = [a for a in installed_apps if a != "slowlab"]

    # 3. Source code integration probe
    resolved_source_path = ""
    source_status = "Not Applicable"
    source_error = None

    if mode == "Local":
        local_path = conn.local_bench_path or frappe.utils.get_bench_path() or os.path.expanduser("~/perfproof-bench")
        local_res = inspect_local_bench(local_path)
        if local_res.get("success"):
            resolved_source_path = local_res.get("apps_dir")
            source_status = "Connected (Local Bench)"
            if not installed_apps:
                installed_apps = [a["app_name"] for a in local_res.get("apps", [])]
        else:
            source_error = local_res.get("error")

    elif mode == "Remote + Git":
        git_url = getattr(conn, "git_repo_url", None)
        git_branch = getattr(conn, "git_branch", "main")
        git_token = ""
        if hasattr(conn, "get_password"):
            try:
                git_token = conn.get_password("git_token") or getattr(conn, "git_token", "")
            except Exception:
                git_token = getattr(conn, "git_token", "")
        else:
            git_token = getattr(conn, "git_token", "")
        if git_url:
            git_res = sync_git_repository(
                connection_name=conn.name or "temp",
                repo_url=git_url,
                branch=git_branch,
                token=git_token,
            )
            if git_res.get("success"):
                resolved_source_path = git_res.get("source_path")
                source_status = f"Cloned Git ({git_branch})"
            else:
                source_error = git_res.get("error")

    # 4. Compute available capabilities
    capabilities = ["REST API Testing", "DocType CRUD", "Concurrent Load Testing"]
    if resolved_source_path:
        capabilities.extend(["Static Python AST Scan", "Doc Events & Hooks Discovery", "Custom Code Risk Map"])
    else:
        capabilities.append("Remote Metadata Discovery (Read-only)")

    return {
        "status": "Connected",
        "user": logged_user,
        "frappe_version": detected_version,
        "apps": installed_apps,
        "source_status": source_status,
        "source_path": resolved_source_path,
        "capabilities": capabilities,
        "error": source_error or "",
    }
