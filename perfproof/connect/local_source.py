import os
import json
import frappe


def inspect_local_bench(bench_path: str) -> dict:
    """Inspect a local Frappe bench directory to find installed apps and source code."""
    bench_path = os.path.expanduser(bench_path or "").rstrip("/")
    if not os.path.isdir(bench_path):
        return {
            "success": False,
            "error": f"Local bench directory `{bench_path}` does not exist.",
            "apps": [],
        }

    apps_dir = os.path.join(bench_path, "apps")
    if not os.path.isdir(apps_dir):
        return {
            "success": False,
            "error": f"No `apps/` directory found in bench `{bench_path}`.",
            "apps": [],
        }

    detected_apps = []
    for entry in sorted(os.listdir(apps_dir)):
        app_full_path = os.path.join(apps_dir, entry)
        if os.path.isdir(app_full_path) and not entry.startswith((".", "__")):
            # Check if it has hooks.py or pyproject.toml
            hooks_file = os.path.join(app_full_path, entry, "hooks.py")
            is_valid_app = os.path.exists(hooks_file) or os.path.exists(
                os.path.join(app_full_path, "pyproject.toml")
            )
            detected_apps.append(
                {
                    "app_name": entry,
                    "path": app_full_path,
                    "is_frappe_app": is_valid_app,
                }
            )

    return {
        "success": True,
        "bench_path": bench_path,
        "apps_dir": apps_dir,
        "apps": detected_apps,
    }

