import re
from perfproof.scenario.validator import validate_scenario


def build_scenario_from_text(text: str) -> dict:
    """Parse natural language intent into a structured, validated PerfProof Scenario."""
    # Look for user count mentions like "500 sales users", "200 users", "300 concurrent users"
    user_matches = re.findall(r'(\d+)\s*(?:[a-zA-Z_]+\s*)?users', text, re.IGNORECASE)
    if user_matches:
        peak_users = sum(int(m) for m in user_matches) if len(user_matches) > 1 else int(user_matches[0])
    else:
        peak_users = 300

    # Build stepped load ramp up
    step1 = max(10, peak_users // 10)
    step2 = max(25, peak_users // 4)
    step3 = max(50, peak_users // 2)
    step4 = int(peak_users * 0.75)
    step5 = peak_users
    steps = sorted(list(set([step1, step2, step3, step4, step5])))

    title = "Simulated Concurrency Test"
    if "month-end" in text.lower():
        title = "Month-End Peak Load"
    elif "flash" in text.lower() or "surge" in text.lower():
        title = "Surge Spike Load"
    elif "standard" in text.lower() or "daily" in text.lower():
        title = "Daily Operational Load"

    roles = []

    # Detect Sales workflow
    if any(k in text.lower() for k in ["sales", "order", "selling"]):
        sales_users = max(10, int(peak_users * 0.45))
        roles.append({
            "role_key": "sales",
            "label": "Sales User",
            "users_at_peak": sales_users,
            "flow": [
                {
                    "step": "sales_order_create",
                    "action": "save",
                    "doctype": "Sales Order",
                    "child_rows": [3, 15],
                    "submit": True,
                },
                {
                    "step": "delivery_note_create",
                    "action": "map",
                    "mapper": "erpnext.selling.doctype.sales_order.sales_order.make_delivery_note",
                    "source": "sales_order_create",
                    "submit": True,
                },
            ],
        })

    # Detect Accounts / Invoicing workflow
    if any(k in text.lower() for k in ["account", "invoice", "billing", "payment", "pdf"]):
        acc_users = max(10, int(peak_users * 0.40))
        roles.append({
            "role_key": "accounts",
            "label": "Accounts User",
            "users_at_peak": acc_users,
            "flow": [
                {
                    "step": "sales_invoice_list",
                    "action": "list_view",
                    "doctype": "Sales Invoice",
                },
                {
                    "step": "sales_invoice_pdf",
                    "action": "print_pdf",
                    "doctype": "Sales Invoice",
                    "print_format": "Standard",
                },
            ],
        })

    # Fallback default if neither matched
    if not roles:
        roles = [
            {
                "role_key": "sales",
                "label": "Sales User",
                "users_at_peak": int(peak_users * 0.6),
                "flow": [
                    {
                        "step": "sales_order_create",
                        "action": "save",
                        "doctype": "Sales Order",
                        "child_rows": [2, 10],
                        "submit": True,
                    }
                ],
            },
            {
                "role_key": "accounts",
                "label": "Accounts User",
                "users_at_peak": int(peak_users * 0.4),
                "flow": [
                    {
                        "step": "invoice_list_view",
                        "action": "list_view",
                        "doctype": "Sales Invoice",
                    }
                ],
            },
        ]

    scenario = {
        "schema_version": 1,
        "title": title,
        "company": "Test Company",
        "load_profile": {
            "type": "stepped",
            "steps_users": steps,
            "stage_duration_sec": 180,
            "spawn_rate_per_sec": 5.0,
        },
        "think_time_sec": [2.0, 6.0],
        "data_spread": "zipf",
        "roles": roles,
    }

    is_valid, err = validate_scenario(scenario)
    if not is_valid:
        raise ValueError(f"Generated scenario invalid: {err}")

    return scenario
