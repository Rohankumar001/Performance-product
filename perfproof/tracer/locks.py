import time
import frappe
from perfproof.compat.internals import get_lock_waits_query


def run_lock_monitor_loop(run_id: str | None = None, interval: float = 0.25):
    """Monitor MariaDB lock waits continuously."""
    query = get_lock_waits_query()
    while True:
        try:
            waits = frappe.db.sql(query, as_dict=True)
            if waits:
                for w in waits:
                    if run_id:
                        frappe.get_doc(
                            {
                                "doctype": "PerfProof Lock Event",
                                "run": run_id,
                                "table_name": w.get("lock_table"),
                                "index_name": w.get("lock_index"),
                                "lock_mode": w.get("lock_mode"),
                                "wait_ms": w.get("wait_ms"),
                                "waiting_sql": str(w.get("waiting_sql", ""))[:500],
                                "blocking_sql": str(w.get("blocking_sql", ""))[:500],
                            }
                        ).insert(ignore_permissions=True)
            time.sleep(interval)
        except KeyboardInterrupt:
            break
        except Exception:
            time.sleep(interval)

