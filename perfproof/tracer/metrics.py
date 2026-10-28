import psutil
import frappe


def sample_system_metrics() -> dict:
    """Sample current CPU, RAM, and MariaDB running threads."""
    cpu_pct = psutil.cpu_percent(interval=None)
    ram = psutil.virtual_memory()

    db_threads = 0
    try:
        res = frappe.db.sql("SHOW GLOBAL STATUS LIKE 'Threads_running'", as_dict=True)
        if res:
            db_threads = int(res[0].get("Value", 0))
    except Exception:
        pass

    return {
        "cpu_percent": cpu_pct,
        "ram_percent": ram.percent,
        "ram_used_gb": round((ram.total - ram.available) / (1024**3), 2),
        "db_threads_running": db_threads,
    }

