"""Pre-configured ERPNext and Frappe Load Test Templates modeled after Apache JMeter test plans."""

TEMPLATES = [
    {
        "id": "sales_order_flow",
        "title": "ERPNext Sales Order Concurrency Flow",
        "description": "Simulates concurrent users creating and querying Sales Orders with customer validation and think times.",
        "category": "ERPNext Business Flow",
        "thread_group": {
            "virtual_users": 20,
            "ramp_up_sec": 5,
            "duration_sec": 30,
            "iterations": 2,
            "think_time_sec": 1.0,
            "concurrency_profile": "Stepped",
        },
        "samplers": [
            {
                "id": "step_auth",
                "name": "Auth / Session Verification",
                "method": "GET",
                "endpoint": "/api/method/frappe.auth.get_logged_user",
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "",
                "expected_status": 200,
                "max_latency_ms": 1000,
            },
            {
                "id": "step_customer",
                "name": "Customer Lookup Sampler",
                "method": "GET",
                "endpoint": "/api/resource/Customer/PerfProof Customer 01",
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "",
                "expected_status": 200,
                "max_latency_ms": 1500,
            },
            {
                "id": "step_create_so",
                "name": "Create Sales Order (POST)",
                "method": "POST",
                "endpoint": "/api/resource/Sales Order",
                "payload": (
                    '{\n'
                    '  "customer": "PerfProof Customer 01",\n'
                    '  "company": "PerfProof Test Company",\n'
                    '  "delivery_date": "2026-12-31",\n'
                    '  "items": [\n'
                    '    {\n'
                    '      "item_code": "PERF-ITEM-001",\n'
                    '      "qty": 1,\n'
                    '      "rate": 250.0\n'
                    '    }\n'
                    '  ]\n'
                    '}'
                ),
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "data.name",
                "variable_name": "sales_order_id",
                "expected_status": 200,
                "max_latency_ms": 4000,
            },
            {
                "id": "step_verify_so",
                "name": "Verify Created Sales Order",
                "method": "GET",
                "endpoint": "/api/resource/Sales Order/{{sales_order_id}}",
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "",
                "expected_status": 200,
                "max_latency_ms": 1500,
            },
        ],
    },
    {
        "id": "concurrent_doctype_burst",
        "title": "High-Concurrency DocType Creation Burst",
        "description": "Simulates 50 concurrent virtual users submitting documents simultaneously to identify MariaDB locking and sequence contention.",
        "category": "Concurrency & Locking",
        "thread_group": {
            "virtual_users": 50,
            "ramp_up_sec": 10,
            "duration_sec": 45,
            "iterations": 2,
            "think_time_sec": 0.5,
            "concurrency_profile": "Linear",
        },
        "samplers": [
            {
                "id": "step_burst_so",
                "name": "Concurrent Sales Order Insertion",
                "method": "POST",
                "endpoint": "/api/resource/Sales Order",
                "payload": (
                    '{\n'
                    '  "customer": "PerfProof Customer 01",\n'
                    '  "company": "PerfProof Test Company",\n'
                    '  "delivery_date": "2026-12-31",\n'
                    '  "items": [\n'
                    '    {\n'
                    '      "item_code": "PERF-ITEM-001",\n'
                    '      "qty": 2,\n'
                    '      "rate": 150.0\n'
                    '    }\n'
                    '  ]\n'
                    '}'
                ),
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "data.name",
                "variable_name": "burst_so_id",
                "expected_status": 200,
                "max_latency_ms": 5000,
            }
        ],
    },
    {
        "id": "rest_api_throughput",
        "title": "High-Throughput REST API Benchmark",
        "description": "Measures read throughput, p95 latency, and database query load for ERPNext items and customer catalogues.",
        "category": "API Benchmark",
        "thread_group": {
            "virtual_users": 30,
            "ramp_up_sec": 5,
            "duration_sec": 30,
            "iterations": 5,
            "think_time_sec": 0.2,
            "concurrency_profile": "Constant",
        },
        "samplers": [
            {
                "id": "step_list_items",
                "name": "List Items API Sampler",
                "method": "GET",
                "endpoint": '/api/resource/Item?fields=["name","item_name","item_group","stock_uom"]&limit_page_length=20',
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "",
                "expected_status": 200,
                "max_latency_ms": 1000,
            },
            {
                "id": "step_list_customers",
                "name": "List Customers API Sampler",
                "method": "GET",
                "endpoint": '/api/resource/Customer?fields=["name","customer_name","customer_group"]&limit_page_length=20',
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "",
                "expected_status": 200,
                "max_latency_ms": 1000,
            },
        ],
    },
]

