import json
import frappe
from perfproof.compat.internals import get_redis_connection


def push_request(trace):
    """Buffer completed request trace data into Redis pipelines."""
    if not trace or not getattr(trace, "run", None):
        return

    try:
        redis_conn = get_redis_connection()
        if not redis_conn:
            return

        run = trace.run
        stage = getattr(trace, "stage", 0)

        # Buffer created documents
        if hasattr(trace, "created_docs") and trace.created_docs:
            created_key = f"pp:{run}:created"
            for dt, dn in trace.created_docs:
                redis_conn.rpush(created_key, json.dumps({"doctype": dt, "name": dn}))

        # Buffer SQL queries
        if hasattr(trace, "queries") and trace.queries:
            pipe = redis_conn.pipeline()
            for q in trace.queries:
                fp_hash, sql_text, duration_ms, callsite = q
                q_key = f"pp:{run}:{stage}:q:{fp_hash}:{callsite[0]}:{callsite[1]}"
                pipe.hincrby(q_key, "count", 1)
                pipe.hincrbyfloat(q_key, "total_ms", duration_ms)
                pipe.hset(q_key, "sql", sql_text)
                pipe.hset(q_key, "file", callsite[0])
                pipe.hset(q_key, "line", callsite[1])
            pipe.execute()

        # Buffer Hooks
        if hasattr(trace, "hooks") and trace.hooks:
            pipe = redis_conn.pipeline()
            for h in trace.hooks:
                dt, event, handler, app, duration_ms = h
                h_key = f"pp:{run}:{stage}:h:{dt}:{event}:{handler}"
                pipe.hincrby(h_key, "count", 1)
                pipe.hincrbyfloat(h_key, "total_ms", duration_ms)
                pipe.hset(h_key, "app", app)
            pipe.execute()

    except Exception as e:
        # Tracer must never break the client request
        frappe.log_error(title="Failed to push request trace to Redis buffer", message=str(e))

