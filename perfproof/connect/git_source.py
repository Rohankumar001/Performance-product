import os
import subprocess
import re
import frappe
from frappe import _


def sanitize_git_url(url: str) -> str:
    """Strip passwords or access tokens from URLs for safe logging."""
    if not url:
        return ""
    return re.sub(r"(https?://)([^@:]+)(:[^@]+)?@", r"\1***@", url)


def sync_git_repository(
    connection_name: str,
    repo_url: str,
    branch: str = "main",
    token: str | None = None,
) -> dict:
    """Clone or pull a Git repository into a local cache directory for AST code analysis."""
    if not repo_url:
        return {"success": False, "error": "Git repository URL is required."}

    # Prepare clone directory under sites/perfproof_sources/<connection_name>
    safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", connection_name)
    bench_path = frappe.utils.get_bench_path() or os.path.expanduser("~/perfproof-bench")
    target_dir = os.path.join(bench_path, "sites", "perfproof_sources", safe_name)
    os.makedirs(os.path.dirname(target_dir), exist_ok=True)

    # Format URL with auth token if provided
    auth_url = repo_url
    if token and repo_url.startswith("https://"):
        auth_url = repo_url.replace("https://", f"https://oauth2:{token}@")

    try:
        if not os.path.isdir(os.path.join(target_dir, ".git")):
            # Clone
            cmd = ["git", "clone", "--depth", "1", "--branch", branch or "main", auth_url, target_dir]
            res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=120)
            if res.returncode != 0:
                err = res.stderr.replace(token or "____", "***") if token else res.stderr
                return {"success": False, "error": f"Git clone failed: {err.strip()}"}
        else:
            # Pull / Fetch
            fetch_cmd = ["git", "-C", target_dir, "fetch", "--depth", "1", "origin", branch or "main"]
            subprocess.run(fetch_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=60)
            checkout_cmd = ["git", "-C", target_dir, "checkout", branch or "main"]
            subprocess.run(checkout_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)

        # Inspect cloned source
        files = os.listdir(target_dir)
        return {
            "success": True,
            "source_path": target_dir,
            "branch": branch,
            "files_count": len(files),
        }
    except Exception as e:
        err_msg = str(e).replace(token or "____", "***") if token else str(e)
        return {"success": False, "error": f"Git operation error: {err_msg}"}

