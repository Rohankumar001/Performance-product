import time
from typing import Any, Dict, Optional, Tuple
from perfproof.load_splitter.config import ExecutionBucketConfig, LoadSplitterPolicy


class RequestClassifier:
    """Classifies incoming requests into isolated execution buckets."""

    def __init__(self, policy: LoadSplitterPolicy):
        self.policy = policy
        # Sort buckets by priority descending so higher priority rules evaluate first
        self.sorted_buckets = sorted(self.policy.buckets, key=lambda b: b.priority, reverse=True)

    def extract_context(
        self,
        payload: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        user: Optional[str] = None,
        user_roles: Optional[list] = None,
    ) -> Dict[str, Any]:
        """Normalize raw request components into an inspectable evaluation tree."""
        payload = payload or {}
        headers = {k.lower(): v for k, v in (headers or {}).items()}

        items = payload.get("items", [])
        items_count = len(items) if isinstance(items, list) else 0

        return {
            "payload": {
                **payload,
                "items_count": items_count,
                "grand_total": payload.get("grand_total") or payload.get("net_total") or 0.0,
                "doctype": payload.get("doctype", ""),
            },
            "headers": headers,
            "user": {
                "name": user or "Guest",
                "roles": user_roles or [],
                "is_admin": (user == "Administrator" or "System Manager" in (user_roles or [])),
            },
            "timestamp": time.time(),
        }

    def classify(self, context: Dict[str, Any], wait_time_ms: float = 0.0) -> Tuple[ExecutionBucketConfig, Dict[str, Any]]:
        """
        Evaluate context against bucket rules and return the winning ExecutionBucketConfig.
        Includes Deficit Anti-Starvation Check: If wait_time_ms exceeds the policy's
        anti_starvation_max_wait_ms, lower priority requests get boosted.
        """
        matched_bucket: Optional[ExecutionBucketConfig] = None
        match_reason = "default_fallback"

        # Check explicit rules
        for bucket in self.sorted_buckets:
            if not bucket.conditions:
                continue

            all_matched = True
            for condition in bucket.conditions:
                if not condition.evaluate(context):
                    all_matched = False
                    break

            if all_matched:
                matched_bucket = bucket
                match_reason = f"matched_rules_for_{bucket.name}"
                break

        # Fallback to default bucket if no rule matched
        if not matched_bucket:
            for bucket in self.sorted_buckets:
                if bucket.name == self.policy.default_bucket:
                    matched_bucket = bucket
                    match_reason = "policy_default_bucket"
                    break

        if not matched_bucket:
            matched_bucket = self.sorted_buckets[0]
            match_reason = "first_available_fallback"

        # Anti-starvation evaluation
        starved = False
        if wait_time_ms > self.policy.anti_starvation_max_wait_ms and matched_bucket.priority < 10:
            starved = True
            # Find next highest tier
            higher_tiers = [b for b in self.sorted_buckets if b.priority > matched_bucket.priority]
            if higher_tiers:
                boosted = higher_tiers[-1]  # Closest higher tier
                match_reason = f"starvation_boost_from_{matched_bucket.name}_to_{boosted.name}"
                matched_bucket = boosted

        metadata = {
            "bucket": matched_bucket.name,
            "priority": matched_bucket.priority,
            "max_concurrency_slots": matched_bucket.max_concurrency_slots,
            "duration_window_ms": matched_bucket.duration_window_ms,
            "timeout_policy": matched_bucket.timeout_policy,
            "match_reason": match_reason,
            "starvation_boost": starved,
            "classified_at": time.time(),
        }

        return matched_bucket, metadata

