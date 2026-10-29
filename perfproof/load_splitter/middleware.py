import functools
import time
from typing import Any, Callable, Dict, Optional
import frappe
from frappe import _
from perfproof.load_splitter.config import LoadSplitterPolicy, load_policy
from perfproof.load_splitter.classifier import RequestClassifier
from perfproof.load_splitter.time_window import TimeWindowSlotManager, SlotAcquisitionTimeout
from perfproof.load_splitter.queue_manager import FallbackDrainManager


_GLOBAL_POLICY: Optional[LoadSplitterPolicy] = None
_GLOBAL_CLASSIFIER: Optional[RequestClassifier] = None
_GLOBAL_SLOT_MGR: Optional[TimeWindowSlotManager] = None
_GLOBAL_DRAIN_MGR: Optional[FallbackDrainManager] = None


def get_components() -> tuple[LoadSplitterPolicy, RequestClassifier, TimeWindowSlotManager, FallbackDrainManager]:
    global _GLOBAL_POLICY, _GLOBAL_CLASSIFIER, _GLOBAL_SLOT_MGR, _GLOBAL_DRAIN_MGR
    if _GLOBAL_POLICY is None:
        _GLOBAL_POLICY = load_policy()
        _GLOBAL_CLASSIFIER = RequestClassifier(_GLOBAL_POLICY)
        _GLOBAL_SLOT_MGR = TimeWindowSlotManager()
        _GLOBAL_DRAIN_MGR = FallbackDrainManager()
    return _GLOBAL_POLICY, _GLOBAL_CLASSIFIER, _GLOBAL_SLOT_MGR, _GLOBAL_DRAIN_MGR


def timed_load_split(
    policy_name: Optional[str] = None,
    slot_acquire_timeout: float = 0.25,
) -> Callable:
    """
    Decorator for Frappe API endpoints and controller functions.
    Dynamically classifies incoming execution into an isolated time-windowed bucket.
    """
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs) -> Any:
            policy, classifier, slot_mgr, drain_mgr = get_components()

            # 1. Build evaluation context
            user = getattr(frappe.session, "user", "Guest") if hasattr(frappe, "session") else "Guest"
            roles = frappe.get_roles(user) if user and user != "Guest" else []
            headers = {}
            if hasattr(frappe, "request") and frappe.request:
                headers = dict(frappe.request.headers or {})

            payload = kwargs.copy()
            if args:
                # If first arg is a Document (e.g. Sales Order), extract dict
                if hasattr(args[0], "as_dict"):
                    payload.update(args[0].as_dict())
                elif isinstance(args[0], dict):
                    payload.update(args[0])

            context = classifier.extract_context(
                payload=payload,
                headers=headers,
                user=user,
                user_roles=roles,
            )

            # 2. Dynamic classification & anti-starvation check
            bucket, meta = classifier.classify(context)

            # 3. Time-windowed concurrency slot leasing
            try:
                with slot_mgr.lease_slot(bucket, timeout_sec=slot_acquire_timeout) as (lease_id, deadline):
                    t_start = time.time()
                    # Execute synchronous workload inside the reserved window
                    result = fn(*args, **kwargs)
                    exec_ms = (time.time() - t_start) * 1000.0

                    # Attach split metadata to response headers if inside HTTP context
                    if hasattr(frappe, "response") and isinstance(frappe.response, dict):
                        frappe.response["_load_splitter"] = {
                            "bucket": bucket.name,
                            "priority": bucket.priority,
                            "lease_id": lease_id,
                            "execution_ms": round(exec_ms, 2),
                            "duration_window_ms": bucket.duration_window_ms,
                        }
                    return result

            except SlotAcquisitionTimeout:
                # 4. Concurrency slot saturated: Fallback Drain Strategy
                handler_path = f"{fn.__module__}.{fn.__qualname__}"
                drain_result = drain_mgr.drain_to_queue(
                    bucket=bucket,
                    handler_path=handler_path,
                    kwargs=kwargs,
                    metadata=meta,
                )
                if hasattr(frappe, "local") and hasattr(frappe.local, "response"):
                    frappe.local.response["http_status_code"] = 202
                return drain_result

        return wrapper
    return decorator

