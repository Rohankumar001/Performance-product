import psutil
import frappe


def check_admission(max_cpu_pct: float = 90.0, max_ram_pct: float = 95.0) -> bool:
    """Checks whether the system can admit more non-critical background or test traffic.
    Returns True if safe to proceed, False if system is under emergency saturation."""
    try:
        cpu = psutil.cpu_percent(interval=None)
        ram = psutil.virtual_memory().percent
        if cpu > max_cpu_pct or ram > max_ram_pct:
            return False
    except Exception:
        pass
    return True

