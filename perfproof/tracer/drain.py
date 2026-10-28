import importlib
import inspect
import json
import os
import frappe
from perfproof.compat.internals import get_redis_connection


def parse_callsite(handler_or_callsite: str | None) -> tuple[str | None, int | None]:
    """Extract file path and line number from a handler path or callsite string."""
    if not handler_or_callsite:
        return None, None

    # Format 1: "/path/to/file.py:123"
    if ":" in handler_or_callsite:
        parts = handler_or_callsite.rsplit(":", 1)
        if len(parts) == 2 and parts[1].isdigit():
            return parts[0], int(parts[1])

    # Format 2: "app.module.submodule.func"
    if "." in handler_or_callsite:
        try:
            mod_path, func_name = handler_or_callsite.rsplit(".", 1)
            mod = importlib.import_module(mod_path)
            func = getattr(mod, func_name, None)
            if func:
                file_path = inspect.getsourcefile(func)
                _, line_no = inspect.getsourcelines(func)
                # Make relative to bench if possible
                bench_path = frappe.utils.get_bench_path()
                if file_path and file_path.startswith(bench_path):
                    file_path = os.path.relpath(file_path, bench_path)
                return file_path, line_no
        except Exception:
            pass

    return handler_or_callsite, 1



def cleanup_orphan_buffers():
    """Scheduled task to clean up old or orphaned Redis trace keys."""
    try:
        redis_conn = get_redis_connection()
        if not redis_conn:
            return
        keys = redis_conn.keys("pp:*:created")
        # Optional house-keeping
    except Exception as e:
        frappe.log_error(title="Failed to cleanup orphan buffers", message=str(e))


def drain_run_buffers(run_id: str):
    """Drain Redis aggregates into database stat DocTypes with bulk_insert."""
    if not run_id:
        return

    redis_conn = get_redis_connection()
    if not redis_conn:
        return

    # Drain created docs
    created_key = f"pp:{run_id}:created"
    doc_seq = 0
    created_entries = []
    while True:
        raw = redis_conn.lpop(created_key)
        if not raw:
            break
        try:
            item = json.loads(raw)
            doc_seq += 1
            created_entries.append(
                (
                    frappe.generate_hash(length=10),
                    run_id,
                    item.get("doctype"),
                    item.get("name"),
                    0,
                    doc_seq,
                )
            )
        except Exception:
            continue

    if created_entries:
        frappe.db.bulk_insert(
            "PerfProof Created Doc",
            ["name", "run", "ref_doctype", "ref_name", "docstatus_at_end", "seq"],
            created_entries,
        )

    # Drain Query Stats
    query_keys = redis_conn.keys(f"pp:{run_id}:*:q:*")
    query_entries = []
    for qk in query_keys:
        qk_str = qk.decode("utf-8") if isinstance(qk, bytes) else qk
        data = redis_conn.hgetall(qk)
        # Decode hash
        data_decoded = {
            (k.decode("utf-8") if isinstance(k, bytes) else k): (v.decode("utf-8") if isinstance(v, bytes) else v)
            for k, v in data.items()
        }

        # Key structure: pp:{run}:{stage}:q:{fp_hash}:{file}:{line}
        parts = qk_str.split(":")
        stage_no = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
        fp_hash = parts[4] if len(parts) > 4 else "unknown"

        query_entries.append(
            (
                frappe.generate_hash(length=10),
                run_id,
                stage_no,
                fp_hash,
                data_decoded.get("sql", "")[:500],
                data_decoded.get("file", "unknown"),
                int(data_decoded.get("line", 0)),
                "custom",
                int(data_decoded.get("count", 1)),
                float(data_decoded.get("total_ms", 0.0)),
                float(data_decoded.get("total_ms", 0.0)) / max(int(data_decoded.get("count", 1)), 1),
            )
        )
        redis_conn.delete(qk)

    if query_entries:
        frappe.db.bulk_insert(
            "PerfProof Query Stat",
            [
                "name",
                "run",
                "stage_no",
                "fingerprint_hash",
                "normalized_sql",
                "callsite_file",
                "callsite_line",
                "app",
                "count",
                "total_ms",
                "p95_ms",
            ],
            query_entries,
        )

    frappe.db.commit()
