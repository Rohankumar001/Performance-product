import sys
import time
import frappe
from perfproof.safety import outbound_mock
from perfproof.safety.signing import verify_signature
from perfproof.tracer.buffer import push_request
from perfproof.tracer.fingerprint import fingerprint

FRAMEWORK_PATHS = (
    "/frappe/database/",
    "/frappe/model/",
    "/frappe/query_builder/",
    "/pypika/",
    "/perfproof/",
    "/frappe/utils/",
)


class RequestTrace:
    def __init__(self, run: str, stage: int, step: str | None, user: str, path: str):
        self.run = run
        self.stage = stage
        self.step = step
        self.user = user
        self.path = path
        self.started = time.perf_counter()
        self.queries = []
        self.hooks = []
        self.created_docs = []
        self.status = None

    def add_query(self, fp_hash: str, sql_text: str, duration_ms: float, callsite: tuple):
        self.queries.append((fp_hash, sql_text, duration_ms, callsite))

    def add_hook(self, doctype: str, event: str, handler: str, app: str, duration_ms: float):
        self.hooks.append((doctype, event, handler, app, duration_ms))

    def record_blocked_call(self, method: str, host: str):
        pass

    def finish(self, status: int | None = None):
        self.status = status
        self.duration_ms = (time.perf_counter() - self.started) * 1000


def _get_callsite():
    """Identify the first non-framework call frame in the stack trace."""
    f = sys._getframe(2)
    depth = 0
    fallback = ("unknown", 0)
    while f is not None and depth < 30:
        fn = f.f_code.co_filename
        if "/apps/" in fn and not any(p in fn for p in FRAMEWORK_PATHS):
            return (fn.split("/apps/", 1)[1], f.f_lineno)
        if fallback == ("unknown", 0) and "/apps/" in fn and "/perfproof/" not in fn:
            fallback = (fn.split("/apps/", 1)[1], f.f_lineno)
        f = f.f_back
        depth += 1
    return fallback


def install_sql_tracer(db):
    """Wrap db.sql to trace queries for tagged requests."""
    if getattr(db, "_pp_orig_sql", None):
        return
    orig_sql = db.sql
    db._pp_orig_sql = orig_sql

    def traced_sql(query, values=(), *args, **kwargs):
        trace = getattr(frappe.local, "perfproof", None)
        t0 = time.perf_counter()
        try:
            return orig_sql(query, values, *args, **kwargs)
        finally:
            if trace is not None:
                duration_ms = (time.perf_counter() - t0) * 1000
                q_str = str(query)
                fp_hash, norm_sql = fingerprint(q_str)
                trace.add_query(fp_hash, norm_sql, duration_ms, _get_callsite())

    db.sql = traced_sql


def before_request():
    """Inspect request headers; activate PerfProof tracer if header is present and valid."""
    req = getattr(frappe.local, "request", None)
    if not req:
        frappe.local.perfproof = None
        return

    run = req.headers.get("X-PerfProof-Run")
    sig = req.headers.get("X-PerfProof-Sig")

    if not run or not verify_signature(run, sig):
        frappe.local.perfproof = None
        return

    outbound_mock.install_once()
    frappe.flags.mute_emails = True

    stage = int(req.headers.get("X-PerfProof-Stage", 0))
    step = req.headers.get("X-PerfProof-Step")

    frappe.local.perfproof = RequestTrace(
        run=run,
        stage=stage,
        step=step,
        user=frappe.session.user,
        path=req.path,
    )
    install_sql_tracer(frappe.db)


def after_request(response=None, request=None):
    """Conclude request trace and push results to Redis buffer."""
    trace = getattr(frappe.local, "perfproof", None)
    if trace is None:
        return

    status = getattr(response, "status_code", 200) if response else 200
    trace.finish(status=status)
    push_request(trace)
    frappe.local.perfproof = None

