import time
import uuid
import threading
from contextlib import contextmanager
from typing import Generator, Optional, Tuple
import frappe
from perfproof.load_splitter.config import ExecutionBucketConfig


class SlotAcquisitionTimeout(Exception):
    """Raised when concurrency slots for a bucket are exhausted and acquisition times out."""
    pass


class DurationWindowExceeded(Exception):
    """Raised when execution takes longer than the allocated duration window."""
    pass


class TimeWindowSlotManager:
    """
    Manages concurrency slot leasing and duration window constraints per execution bucket.
    Uses Redis keys for distributed benches or local thread semaphores as fallback.
    """

    def __init__(self, key_prefix: str = "perfproof:splitter"):
        self.key_prefix = key_prefix
        self._local_locks: dict[str, threading.Semaphore] = {}
        self._lock_mutex = threading.Lock()

    def _get_local_semaphore(self, bucket_name: str, slots: int) -> threading.Semaphore:
        with self._lock_mutex:
            if bucket_name not in self._local_locks:
                self._local_locks[bucket_name] = threading.Semaphore(slots)
            return self._local_locks[bucket_name]

    def _get_redis_client(self):
        return getattr(frappe.cache, "redis", frappe.cache)

    def _acquire_redis_slot(self, bucket: ExecutionBucketConfig, lease_id: str, timeout_sec: float) -> bool:
        """Atomic slot lease in Redis with TTL expiration to prevent deadlocks."""
        try:
            r = self._get_redis_client()
            slot_key = f"{self.key_prefix}:slots:{bucket.name}"
            ttl_sec = max(2, int((bucket.duration_window_ms * 2) / 1000) + 1)

            # Lua script to check current slot count and add if under max_concurrency_slots
            lua_acquire = """
            local key = KEYS[1]
            local lease_id = ARGV[1]
            local max_slots = tonumber(ARGV[2])
            local ttl = tonumber(ARGV[3])
            local now = tonumber(ARGV[4])

            -- Remove expired leases
            redis.call('ZREMRANGEBYSCORE', key, '-inf', now)

            local current_count = redis.call('ZCARD', key)
            if current_count < max_slots then
                redis.call('ZADD', key, now + ttl, lease_id)
                redis.call('EXPIRE', key, ttl * 2)
                return 1
            else
                return 0
            end
            """
            deadline = time.time() + timeout_sec
            while time.time() <= deadline:
                now = time.time()
                res = r.eval(lua_acquire, [slot_key], [lease_id, bucket.max_concurrency_slots, ttl_sec, now])
                if res == 1:
                    return True
                time.sleep(0.02)
            return False
        except Exception:
            # Fallback to local semaphore if Redis eval fails
            sem = self._get_local_semaphore(bucket.name, bucket.max_concurrency_slots)
            return sem.acquire(timeout=timeout_sec)

    def _release_redis_slot(self, bucket: ExecutionBucketConfig, lease_id: str):
        """Release slot lease in Redis."""
        try:
            r = self._get_redis_client()
            slot_key = f"{self.key_prefix}:slots:{bucket.name}"
            r.zrem(slot_key, lease_id)
        except Exception:
            sem = self._get_local_semaphore(bucket.name, bucket.max_concurrency_slots)
            try:
                sem.release()
            except ValueError:
                pass

    @contextmanager
    def lease_slot(
        self,
        bucket: ExecutionBucketConfig,
        timeout_sec: float = 0.5,
    ) -> Generator[Tuple[str, float], None, None]:
        """
        Lease a concurrency slot and yield (lease_id, deadline_timestamp).
        Automatically releases slot on block exit.
        """
        lease_id = str(uuid.uuid4())[:8]
        acquired = self._acquire_redis_slot(bucket, lease_id, timeout_sec)

        if not acquired:
            raise SlotAcquisitionTimeout(
                f"Concurrency slot limit ({bucket.max_concurrency_slots}) saturated for bucket '{bucket.name}'"
            )

        start_time = time.time()
        window_sec = bucket.duration_window_ms / 1000.0
        deadline = start_time + window_sec

        try:
            yield lease_id, deadline
        finally:
            self._release_redis_slot(bucket, lease_id)
            elapsed_ms = (time.time() - start_time) * 1000.0
            # Track slot metric in Redis
            try:
                r = frappe.cache
                r.hincrby(f"{self.key_prefix}:stats:{bucket.name}", "total_executed", 1)
                r.hincrbyfloat(f"{self.key_prefix}:stats:{bucket.name}", "total_execution_ms", elapsed_ms)
            except Exception:
                pass
