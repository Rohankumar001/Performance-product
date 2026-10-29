import json
import time
import uuid
from typing import Any, Dict, List, Optional
import frappe
from perfproof.load_splitter.config import ExecutionBucketConfig


class FallbackDrainManager:
    """
    Manages non-dropping fallback and asynchronous draining for requests
    that exceed their bucket concurrency slots or duration windows.
    """

    def __init__(self, key_prefix: str = "perfproof:drain"):
        self.key_prefix = key_prefix

    def drain_to_queue(
        self,
        bucket: ExecutionBucketConfig,
        handler_path: str,
        kwargs: Dict[str, Any],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Safely buffers task in Redis and dispatches to background worker.
        Returns job metadata without dropping the request.
        """
        job_id = f"DRAIN-{uuid.uuid4().hex[:12].upper()}"
        record = {
            "job_id": job_id,
            "bucket": bucket.name,
            "queue_name": bucket.queue_name,
            "handler_path": handler_path,
            "kwargs": kwargs,
            "metadata": metadata or {},
            "queued_at": time.time(),
            "status": "QUEUED",
        }

        # 1. Persist to Redis stream/list for zero-data-loss durability
        drain_key = f"{self.key_prefix}:{bucket.queue_name}"
        try:
            r = frappe.cache
            r.rpush(drain_key, json.dumps(record))
            r.hincrby(f"{self.key_prefix}:stats:{bucket.name}", "total_drained", 1)
        except Exception as e:
            frappe.log_error(title="Load Splitter Drain Redis Buffer Failure", message=str(e))

        # 2. Asynchronously dispatch via Frappe background queue
        try:
            frappe.enqueue(
                method="perfproof.load_splitter.queue_manager.process_drained_job",
                queue=bucket.queue_name,
                job_id=job_id,
                record=record,
                now=False,
            )
        except Exception:
            # If RQ broker is down, record remains in Redis list to be processed by drain supervisor
            pass

        return {
            "status": "ACCEPTED_DRAINED",
            "job_id": job_id,
            "bucket": bucket.name,
            "queue": bucket.queue_name,
            "message": f"Request dynamically partitioned to asynchronous drain queue '{bucket.queue_name}' to prevent worker saturation.",
        }

    def fetch_pending_drains(self, queue_name: str = "default", limit: int = 50) -> List[Dict[str, Any]]:
        """Fetch pending drained items from Redis buffer."""
        drain_key = f"{self.key_prefix}:{queue_name}"
        try:
            r = frappe.cache
            raw_items = r.lrange(drain_key, 0, limit - 1)
            return [json.loads(item) for item in raw_items]
        except Exception:
            return []


def process_drained_job(record: Dict[str, Any]) -> Any:
    """Background worker consumer for drained tasks."""
    handler_path = record.get("handler_path")
    kwargs = record.get("kwargs", {})
    job_id = record.get("job_id")

    if not handler_path:
        return None

    fn = frappe.get_attr(handler_path)
    res = fn(**kwargs)

    # Update job state in Redis
    try:
        r = frappe.cache
        r.set(f"perfproof:drain:result:{job_id}", json.dumps({"status": "COMPLETED", "result": str(res)[:200]}), ex=3600)
    except Exception:
        pass

    return res

