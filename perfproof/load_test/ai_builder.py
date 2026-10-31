"""AI & LLM Scenario Generation and Test Plan Synthesis."""

import json
import re
from typing import Any, Dict
import frappe


def generate_ai_test_plan(prompt: str) -> Dict[str, Any]:
    """Generate an Apache JMeter-compatible test plan from natural language prompt."""
    prompt_lower = prompt.lower()

    # 1. Extract Virtual Users / Threads
    user_match = re.search(r"(\d+)\s*(?:virtual\s*)?(?:concurrent\s*)?users?", prompt_lower)
    if user_match:
        vus = int(user_match.group(1))
    elif "surge" in prompt_lower or "spike" in prompt_lower:
        vus = 50
    elif "heavy" in prompt_lower or "peak" in prompt_lower:
        vus = 35
    else:
        vus = 15

    # 2. Extract Ramp-up and Duration
    ramp_match = re.search(r"(\d+)\s*(?:sec|second|s)\s*ramp", prompt_lower)
    ramp_up = int(ramp_match.group(1)) if ramp_match else max(3, vus // 5)

    duration_match = re.search(r"(\d+)\s*(?:min|minute|m)", prompt_lower)
    if duration_match:
        duration_sec = int(duration_match.group(1)) * 60
    else:
        duration_sec = 30

    think_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:sec|second|s)?\s*think", prompt_lower)
    think_time = float(think_match.group(1)) if think_match else 1.0

    profile = "Stepped"
    if "spike" in prompt_lower or "surge" in prompt_lower:
        profile = "Spike"
    elif "constant" in prompt_lower or "steady" in prompt_lower:
        profile = "Constant"

    # 3. Synthesize Title
    if "sales order" in prompt_lower:
        title = f"AI Generated: {vus} Users Sales Order Concurrency"
    elif "quotation" in prompt_lower:
        title = f"AI Generated: {vus} Users Quotation Burst"
    elif "item" in prompt_lower or "read" in prompt_lower or "catalog" in prompt_lower:
        title = f"AI Generated: {vus} Users Item Catalog Benchmark"
    else:
        title = f"AI Generated: {vus} Virtual Users Operational Load"

    # 4. Synthesize HTTP Samplers based on intent
    samplers = []

    # Step 1: Always include session auth verification
    samplers.append({
        "id": "step_ai_auth",
        "name": "Auth Session Check",
        "method": "GET",
        "endpoint": "/api/method/frappe.auth.get_logged_user",
        "payload": "{}",
        "headers": '{"Content-Type": "application/json"}',
        "extract_variable": "",
        "expected_status": 200,
        "max_latency_ms": 1000,
    })

    if "quotation" in prompt_lower:
        samplers.append({
            "id": "step_ai_quotation",
            "name": "Create Quotation (POST)",
            "method": "POST",
            "endpoint": "/api/resource/Quotation",
            "payload": json.dumps({
                "party_name": "Test Customer",
                "company": "Pre production Setup",
                "transaction_date": "2026-11-01",
                "valid_till": "2026-11-30",
                "items": [{"item_code": "TEST-ITEM-01", "qty": 2, "rate": 200.0}],
            }, indent=2),
            "headers": '{"Content-Type": "application/json"}',
            "extract_variable": "data.name",
            "variable_name": "quotation_id",
            "expected_status": 200,
            "max_latency_ms": 3500,
        })
    elif "item" in prompt_lower or "catalog" in prompt_lower or "read" in prompt_lower:
        samplers.append({
            "id": "step_ai_items",
            "name": "Query Item Catalog",
            "method": "GET",
            "endpoint": '/api/resource/Item?fields=["name","item_name","stock_uom"]&limit_page_length=25',
            "payload": "{}",
            "headers": '{"Content-Type": "application/json"}',
            "extract_variable": "",
            "expected_status": 200,
            "max_latency_ms": 1200,
        })
        samplers.append({
            "id": "step_ai_customers",
            "name": "Query Customer Registry",
            "method": "GET",
            "endpoint": '/api/resource/Customer?fields=["name","customer_name"]&limit_page_length=20',
            "payload": "{}",
            "headers": '{"Content-Type": "application/json"}',
            "extract_variable": "",
            "expected_status": 200,
            "max_latency_ms": 1200,
        })
    else:
        # Default Sales Order Flow
        samplers.append({
            "id": "step_ai_cust",
            "name": "Customer Profile Validation",
            "method": "GET",
            "endpoint": "/api/resource/Customer/Test Customer",
            "payload": "{}",
            "headers": '{"Content-Type": "application/json"}',
            "extract_variable": "",
            "expected_status": 200,
            "max_latency_ms": 1500,
        })
        samplers.append({
            "id": "step_ai_so_create",
            "name": "Concurrent Sales Order Insertion",
            "method": "POST",
            "endpoint": "/api/resource/Sales Order",
            "payload": json.dumps({
                "customer": "Test Customer",
                "company": "Pre production Setup",
                "delivery_date": "2026-11-20",
                "items": [{"item_code": "TEST-ITEM-01", "qty": 1, "rate": 300.0}],
            }, indent=2),
            "headers": '{"Content-Type": "application/json"}',
            "extract_variable": "data.name",
            "variable_name": "sales_order_id",
            "expected_status": 200,
            "max_latency_ms": 4500,
        })
        samplers.append({
            "id": "step_ai_so_verify",
            "name": "Verify Created Sales Order",
            "method": "GET",
            "endpoint": "/api/resource/Sales Order/{{sales_order_id}}",
            "payload": "{}",
            "headers": '{"Content-Type": "application/json"}',
            "extract_variable": "",
            "expected_status": 200,
            "max_latency_ms": 1500,
        })

    return {
        "title": title,
        "connection_name": "Local Bench (pp.localhost)",
        "ai_prompt": prompt,
        "thread_group": {
            "virtual_users": vus,
            "ramp_up_sec": ramp_up,
            "duration_sec": duration_sec,
            "iterations": 2,
            "think_time_sec": think_time,
            "concurrency_profile": profile,
        },
        "samplers": samplers,
    }
