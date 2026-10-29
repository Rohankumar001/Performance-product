import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class RuleCondition:
    field: str  # e.g., "payload.items_count", "headers.x-priority", "user.role"
    operator: str  # e.g., "gt", "lt", "eq", "contains", "in"
    value: Any

    def evaluate(self, context: Dict[str, Any]) -> bool:
        # Extract nested field using dot notation
        current = context
        for part in self.field.split("."):
            if isinstance(current, dict):
                current = current.get(part)
            else:
                current = getattr(current, part, None)
            if current is None:
                break

        if self.operator == "gt":
            try:
                return float(current or 0) > float(self.value)
            except (ValueError, TypeError):
                return False
        elif self.operator == "lt":
            try:
                return float(current or 0) < float(self.value)
            except (ValueError, TypeError):
                return False
        elif self.operator == "gte":
            try:
                return float(current or 0) >= float(self.value)
            except (ValueError, TypeError):
                return False
        elif self.operator == "lte":
            try:
                return float(current or 0) <= float(self.value)
            except (ValueError, TypeError):
                return False
        elif self.operator == "eq":
            return str(current) == str(self.value)
        elif self.operator == "contains":
            return self.value in str(current or "")
        elif self.operator == "in":
            return current in self.value if isinstance(self.value, (list, set, tuple)) else False
        return False


@dataclass
class ExecutionBucketConfig:
    name: str
    priority: int  # 1 (lowest) to 10 (highest)
    weight: float  # Relative scheduling quantum (e.g. 1.0, 2.0)
    max_concurrency_slots: int  # Maximum concurrent execution slots
    duration_window_ms: int  # Maximum execution time window allowed
    timeout_policy: str = "drain_to_queue"  # drain_to_queue | reject | degrade_graceful
    queue_name: str = "default"  # Redis queue for overflow
    conditions: List[RuleCondition] = field(default_factory=list)


@dataclass
class LoadSplitterPolicy:
    policy_name: str
    target_endpoint: str
    default_bucket: str
    anti_starvation_max_wait_ms: int = 5000  # Virtual priority boost threshold
    buckets: List[ExecutionBucketConfig] = field(default_factory=list)


DEFAULT_LOAD_SPLITTER_POLICY = {
    "policy_name": "sales_order_splitter",
    "target_endpoint": "/api/resource/Sales Order",
    "default_bucket": "standard_interactive",
    "anti_starvation_max_wait_ms": 3000,
    "buckets": [
        {
            "name": "critical_express",
            "priority": 10,
            "weight": 4.0,
            "max_concurrency_slots": 8,
            "duration_window_ms": 500,
            "timeout_policy": "drain_to_queue",
            "queue_name": "critical",
            "conditions": [
                {"field": "payload.items_count", "operator": "lte", "value": 2},
                {"field": "headers.x-express-order", "operator": "eq", "value": "1"}
            ]
        },
        {
            "name": "standard_interactive",
            "priority": 5,
            "weight": 2.0,
            "max_concurrency_slots": 6,
            "duration_window_ms": 1500,
            "timeout_policy": "drain_to_queue",
            "queue_name": "default",
            "conditions": [
                {"field": "payload.items_count", "operator": "lte", "value": 10}
            ]
        },
        {
            "name": "bulk_heavy_batch",
            "priority": 2,
            "weight": 1.0,
            "max_concurrency_slots": 2,
            "duration_window_ms": 5000,
            "timeout_policy": "drain_to_queue",
            "queue_name": "long",
            "conditions": [
                {"field": "payload.items_count", "operator": "gt", "value": 10}
            ]
        }
    ]
}


def load_policy(policy_data: Optional[Dict[str, Any]] = None) -> LoadSplitterPolicy:
    """Load and validate policy configuration."""
    raw = policy_data or DEFAULT_LOAD_SPLITTER_POLICY

    buckets = []
    for b in raw.get("buckets", []):
        conds = [
            RuleCondition(field=c["field"], operator=c["operator"], value=c["value"])
            for c in b.get("conditions", [])
        ]
        bucket = ExecutionBucketConfig(
            name=b["name"],
            priority=b.get("priority", 5),
            weight=b.get("weight", 1.0),
            max_concurrency_slots=b.get("max_concurrency_slots", 4),
            duration_window_ms=b.get("duration_window_ms", 2000),
            timeout_policy=b.get("timeout_policy", "drain_to_queue"),
            queue_name=b.get("queue_name", "default"),
            conditions=conds,
        )
        buckets.append(bucket)

    return LoadSplitterPolicy(
        policy_name=raw.get("policy_name", "default_policy"),
        target_endpoint=raw.get("target_endpoint", "*"),
        default_bucket=raw.get("default_bucket", "standard_interactive"),
        anti_starvation_max_wait_ms=raw.get("anti_starvation_max_wait_ms", 3000),
        buckets=buckets,
    )

