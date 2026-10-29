import time
import frappe
from frappe import _
from perfproof.load_splitter.middleware import timed_load_split, get_components


@frappe.whitelist(allow_guest=True)
@timed_load_split()
def process_order(items_count: int = 1, express: int = 0, payload_data: str = None) -> dict:
    """
    Whitelisted test endpoint demonstrating Dynamic Time-Windowed Load Splitting.
    Workload processing duration simulates work proportional to items_count.
    """
    items_count = int(items_count or 1)
    express = int(express or 0)

    # Simulated controller workload
    work_time_ms = min(150, max(20, items_count * 5))
    time.sleep(work_time_ms / 1000.0)

    return {
        "status": "COMPLETED",
        "processed_items": items_count,
        "is_express": bool(express),
        "timestamp": time.time(),
    }


@frappe.whitelist()
def get_splitter_stats() -> dict:
    """Get real-time slot and drain telemetry across all buckets."""
    policy, _, _, _ = get_components()
    r = frappe.cache
    stats = {}

    for b in policy.buckets:
        stat_key = f"perfproof:splitter:stats:{b.name}"
        slot_key = f"perfproof:splitter:slots:{b.name}"
        drain_stat_key = f"perfproof:drain:stats:{b.name}"

        try:
            total_exec = int(r.hget(stat_key, "total_executed") or 0)
            total_ms = float(r.hget(stat_key, "total_execution_ms") or 0.0)
            avg_ms = round(total_ms / max(total_exec, 1), 2)
            active_slots = r.zcard(slot_key) or 0
            total_drained = int(r.hget(drain_stat_key, "total_drained") or 0)
        except Exception:
            total_exec = 0
            avg_ms = 0.0
            active_slots = 0
            total_drained = 0

        stats[b.name] = {
            "priority": b.priority,
            "max_slots": b.max_concurrency_slots,
            "active_slots": active_slots,
            "duration_window_ms": b.duration_window_ms,
            "total_executed": total_exec,
            "avg_execution_ms": avg_ms,
            "total_drained": total_drained,
        }

    return {
        "policy": policy.policy_name,
        "target_endpoint": policy.target_endpoint,
        "buckets": stats,
    }

