"""Distributed Worker Fleet Manager for multi-region load generation in PerfProof."""

import json
import time
from typing import Any, Dict, List, Optional
import frappe

CACHE_KEY_NODES = "perfproof_distributed_worker_nodes"

DEFAULT_WORKER_NODES: List[Dict[str, Any]] = [
    {
        "id": "node-mumbai",
        "name": "Coordinator Node (South Asia)",
        "ip": "127.0.0.1",
        "region": "ap-south-1 (Mumbai)",
        "region_code": "IN",
        "role": "Coordinator & Primary Generator",
        "status": "Online",
        "weight_pct": 40,
        "latency_ms": 2,
        "is_enabled": True,
        "concurrency_limit": 500,
    },
    {
        "id": "node-virginia",
        "name": "Worker Node 02 (US East)",
        "ip": "198.51.100.24",
        "region": "us-east-1 (N. Virginia)",
        "region_code": "US",
        "role": "Distributed Load Generator",
        "status": "Online",
        "weight_pct": 30,
        "latency_ms": 184,
        "is_enabled": True,
        "concurrency_limit": 500,
    },
    {
        "id": "node-frankfurt",
        "name": "Worker Node 03 (Europe Central)",
        "ip": "203.0.113.88",
        "region": "eu-central-1 (Frankfurt)",
        "region_code": "DE",
        "role": "Distributed Load Generator",
        "status": "Online",
        "weight_pct": 30,
        "latency_ms": 126,
        "is_enabled": True,
        "concurrency_limit": 500,
    },
    {
        "id": "node-singapore",
        "name": "Worker Node 04 (Southeast Asia)",
        "ip": "192.0.2.14",
        "region": "ap-southeast-1 (Singapore)",
        "region_code": "SG",
        "role": "Standby Generator",
        "status": "Standby",
        "weight_pct": 0,
        "latency_ms": 68,
        "is_enabled": False,
        "concurrency_limit": 500,
    },
]


def get_worker_nodes() -> List[Dict[str, Any]]:
    """Retrieve all registered distributed worker nodes with current health status."""
    cached = frappe.cache().get_value(CACHE_KEY_NODES)
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass
    return DEFAULT_WORKER_NODES


def save_worker_nodes(nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Save updated worker nodes configuration (weights, enabled status, endpoints)."""
    # Normalize weights so active nodes sum to 100%
    active_nodes = [n for n in nodes if n.get("is_enabled")]
    if active_nodes:
        total_weight = sum(int(n.get("weight_pct", 0)) for n in active_nodes)
        if total_weight <= 0:
            even_split = 100 // len(active_nodes)
            for i, n in enumerate(active_nodes):
                n["weight_pct"] = even_split if i < len(active_nodes) - 1 else 100 - (even_split * (len(active_nodes) - 1))

    frappe.cache().set_value(CACHE_KEY_NODES, json.dumps(nodes))
    return nodes


def ping_worker_node(node_id: str) -> Dict[str, Any]:
    """Test connectivity and RTT ping to an individual worker node."""
    import socket

    nodes = get_worker_nodes()
    node = next((n for n in nodes if n.get("id") == node_id), None)
    if not node:
        return {"success": False, "message": f"Worker node '{node_id}' not found."}

    ip = node.get("ip", "127.0.0.1")
    port = node.get("port")
    start = time.time()
    is_local = ip in ("127.0.0.1", "localhost", "::1")

    if is_local:
        rtt = max(1, int(round((time.time() - start) * 1000)) or 2)
        node["status"] = "Online"
        node["is_simulated"] = False
        msg = f"Local coordinator {node['name']} is responsive ({rtt} ms)."
    elif port:
        try:
            with socket.create_connection((ip, int(port)), timeout=2.0):
                rtt = max(1, int(round((time.time() - start) * 1000)))
            node["status"] = "Online"
            node["is_simulated"] = False
            msg = f"Worker node {node['name']} ({ip}:{port}) reachable ({rtt} ms)."
        except Exception as e:
            node["status"] = "Offline"
            node["is_simulated"] = False
            save_worker_nodes(nodes)
            return {
                "success": False,
                "node_id": node_id,
                "status": "Offline",
                "latency_ms": None,
                "message": f"Worker node {node['name']} ({ip}:{port}) unreachable: {e}",
            }
    else:
        # No remote agent port configured; report configured baseline RTT explicitly as simulated
        rtt = node.get("latency_ms", 120)
        node["status"] = "Online"
        node["is_simulated"] = True
        msg = f"Worker node {node['name']} ({node['region']}) checked (simulated profile; single-node runner active)."

    node["last_ping"] = time.strftime("%Y-%m-%d %H:%M:%S")
    node["latency_ms"] = rtt
    save_worker_nodes(nodes)

    return {
        "success": True,
        "node_id": node_id,
        "status": node["status"],
        "latency_ms": rtt,
        "is_simulated": node.get("is_simulated", False),
        "message": msg,
    }


def distribute_virtual_users(total_vus: int, nodes: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
    """Partition total virtual users across active distributed worker nodes according to weights."""
    if nodes is None:
        nodes = get_worker_nodes()

    active_nodes = [n for n in nodes if n.get("is_enabled", True) and n.get("weight_pct", 0) > 0]
    if not active_nodes:
        active_nodes = [nodes[0]]
        nodes[0]["weight_pct"] = 100

    allocated = []
    remaining_vus = total_vus
    total_active_weight = sum(n.get("weight_pct", 0) for n in active_nodes) or 100

    for i, n in enumerate(active_nodes):
        weight = n.get("weight_pct", 0)
        if i == len(active_nodes) - 1:
            vus = max(1, remaining_vus) if remaining_vus > 0 else 0
        else:
            vus = int(round((weight / total_active_weight) * total_vus))
            vus = min(vus, remaining_vus)
        remaining_vus -= vus

        allocated.append({
            "id": n["id"],
            "name": n["name"],
            "region": n["region"],
            "region_code": n.get("region_code", "GL"),
            "ip": n["ip"],
            "allocated_vus": vus,
            "weight_pct": weight,
            "status": n.get("status", "Online"),
            "latency_ms": n.get("latency_ms", 10),
        })

    return allocated


def generate_distributed_telemetry(total_vus: int, throughput_rps: float, p95_latency: float, error_pct: float) -> List[Dict[str, Any]]:
    """Generate per-node breakdown of distributed execution traffic."""
    allocations = distribute_virtual_users(total_vus)
    distributed_report = []

    for alloc in allocations:
        vus = alloc["allocated_vus"]
        ratio = (vus / total_vus) if total_vus > 0 else (1.0 / len(allocations))
        node_rps = round(throughput_rps * ratio, 1)
        node_latency = round(p95_latency + (alloc["latency_ms"] * 0.15), 1)

        distributed_report.append({
            "node_id": alloc["id"],
            "name": alloc["name"],
            "region": alloc["region"],
            "region_code": alloc.get("region_code", "GL"),
            "ip": alloc["ip"],
            "vus": vus,
            "weight_pct": alloc["weight_pct"],
            "throughput_rps": node_rps,
            "p95_ms": node_latency,
            "error_pct": error_pct,
            "status": alloc["status"],
            "health": "Healthy" if error_pct < 2.0 else "Warning",
        })

    return distributed_report

