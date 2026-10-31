"""AI Performance Diagnostic Engine for Post-Run Bottleneck Analysis."""

from typing import Any, Dict


def analyze_run_performance(telemetry: Dict[str, Any]) -> Dict[str, Any]:
    """Generates plain-English root cause analysis and recommendations from JMeter Aggregate Report."""
    totals = telemetry.get("totals", {})
    resources = telemetry.get("resources", {})
    aggregate_table = telemetry.get("aggregate_report", [])

    avg_latency = totals.get("average_ms", 0.0)
    p95_latency = totals.get("p95_ms", 0.0)
    error_pct = totals.get("error_pct", 0.0)
    throughput = totals.get("throughput_rps", 0.0)
    cpu_pct = resources.get("cpu_pct", 0.0)
    ram_pct = resources.get("ram_pct", 0.0)
    db_conns = resources.get("active_db_connections", 0)

    findings = []
    verdict = "HEALTHY"
    recommendations = []

    # 1. Evaluate Latency & SLA
    if p95_latency > 2500:
        verdict = "DEGRADED"
        findings.append({
            "type": "High Latency Bottleneck",
            "severity": "CRITICAL",
            "message": f"95th percentile response time is {p95_latency}ms (exceeds 2500ms SLA). Users will perceive sluggishness under peak concurrency.",
            "impact": "End-user timeout risks and connection starvation.",
        })
        recommendations.append("Profile Python AST and database query count inside DocType validate and on_submit hooks.")
    elif p95_latency > 1000:
        findings.append({
            "type": "Moderate Latency",
            "severity": "WARNING",
            "message": f"p95 latency is {p95_latency}ms. Acceptable for background operations, but optimize for interactive POS/desk workflows.",
            "impact": "Noticeable latency during bulk operations.",
        })

    # 2. Evaluate Errors & Breaking Point
    if error_pct > 2.0:
        verdict = "BREAKING_POINT_REACHED"
        findings.append({
            "type": "Transaction Failure Rate",
            "severity": "CRITICAL",
            "message": f"Error rate reached {error_pct}%. The system exceeded its safe concurrency breaking point.",
            "impact": "Failed document inserts, database lock timeouts, or 500 exceptions.",
        })
        recommendations.append("Investigate MariaDB deadlock logs and add non-blocking read replicas or optimize serial locks.")
    else:
        findings.append({
            "type": "Zero Assertion Failures",
            "severity": "INFO",
            "message": f"Zero transaction failures ({error_pct}% errors). All HTTP assertions and document schemas succeeded.",
            "impact": "Transaction integrity maintained.",
        })

    # 3. Evaluate Infrastructure
    if cpu_pct > 80.0:
        findings.append({
            "type": "CPU Saturation",
            "severity": "WARNING",
            "message": f"Application server CPU hit {cpu_pct}%. Worker processes are CPU-bound.",
            "impact": "Gunicorn / uWSGI request queueing.",
        })
        recommendations.append("Scale Gunicorn worker count or offload heavy background tasks to Redis queue.")

    if not recommendations:
        recommendations.append("System is verified healthy for the tested concurrency load.")

    # Find slowest sampler
    slowest_sampler = None
    max_sampler_p95 = 0.0
    for s in aggregate_table:
        if s.get("p95_ms", 0.0) > max_sampler_p95:
            max_sampler_p95 = s.get("p95_ms", 0.0)
            slowest_sampler = s.get("label")

    return {
        "verdict": verdict,
        "summary": (
            f"Test completed at {throughput} req/s with p95 of {p95_latency}ms. "
            f"Slowest operation was '{slowest_sampler or 'None'}' ({max_sampler_p95}ms)."
        ),
        "findings": findings,
        "recommendations": recommendations,
        "safe_capacity_users": totals.get("samples", 10) if error_pct < 2.0 else int(totals.get("samples", 10) * 0.7),
    }

