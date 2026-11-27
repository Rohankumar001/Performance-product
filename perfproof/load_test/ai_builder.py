"""AI & LLM Scenario Generation and Test Plan Synthesis with Dynamic ERPNext Schema Introspection."""

import json
import os
import re
from typing import Any, Dict, List, Optional
import frappe
from frappe.utils import today, add_days


def generate_ai_test_plan(prompt: str) -> Dict[str, Any]:
    """Generate an Apache JMeter-compatible test plan from natural language prompt.
    
    Understands user intent, dynamically fetches target DocType and API endpoints from
    the live Frappe instance, introspects mandatory fields and child tables, resolves
    real database records for foreign keys, and synthesizes valid JSON payloads.
    Also leverages external LLMs (Anthropic, OpenAI, Gemini) if configured in PerfProof Settings.
    """
    prompt_lower = (prompt or "").lower().strip()

    # 1. Extract Virtual Users / Threads
    user_match = re.search(r"(\d+)\s*(?:virtual\s*)?(?:concurrent\s*)?(?:users?|vus?|threads?|orders?|items?|records?|requests?|transactions?)", prompt_lower)
    if user_match:
        vus = int(user_match.group(1))
    else:
        # Check all numbers in prompt
        all_nums = [int(n) for n in re.findall(r"\b\d+\b", prompt_lower) if 1 <= int(n) <= 10000]
        if all_nums:
            vus = max(all_nums)
        elif "surge" in prompt_lower or "spike" in prompt_lower:
            vus = 50
        elif "heavy" in prompt_lower or "peak" in prompt_lower:
            vus = 35
        else:
            vus = 20

    # 2. Extract Ramp-up and Duration
    ramp_match = re.search(r"(\d+)\s*(?:sec|second|s)\s*ramp", prompt_lower)
    ramp_up = int(ramp_match.group(1)) if ramp_match else max(2, min(10, vus // 5))

    duration_match = re.search(r"(\d+)\s*(?:min|minute|m)", prompt_lower)
    if duration_match:
        duration_sec = int(duration_match.group(1)) * 60
    else:
        duration_sec_match = re.search(r"(\d+)\s*(?:sec|second|s)\s*duration", prompt_lower)
        duration_sec = int(duration_sec_match.group(1)) if duration_sec_match else 30

    think_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:sec|second|s)?\s*think", prompt_lower)
    think_time = float(think_match.group(1)) if think_match else 1.0

    profile = "Stepped"
    if "spike" in prompt_lower or "surge" in prompt_lower:
        profile = "Spike"
    elif "constant" in prompt_lower or "steady" in prompt_lower:
        profile = "Constant"

    # 3. Detect Target DocTypes from Prompt
    doctype_names = _detect_target_doctypes(prompt_lower)

    # 4. Check if External LLM is Configured
    primary_dt = doctype_names[0]
    llm_plan = _try_external_llm_plan(prompt, primary_dt, vus, ramp_up, duration_sec, think_time, profile)
    if llm_plan:
        llm_plan["plan"] = llm_plan
        return llm_plan

    # 5. Execute Built-in Intelligent Schema & Payload Synthesis
    return _build_schema_driven_plan(
        prompt=prompt,
        doctype_names=doctype_names,
        vus=vus,
        ramp_up=ramp_up,
        duration_sec=duration_sec,
        think_time=think_time,
        profile=profile,
    )


def _detect_target_doctypes(prompt_lower: str) -> List[str]:
    """Identify all target DocTypes mentioned in natural language prompt."""
    common_doctypes = [
        (r"\b(?:[p]?urchase\s*orders?|po)\b", "Purchase Order"),
        (r"\b(?:sales\s*orders?|so)\b", "Sales Order"),
        (r"\b(?:sales\s*invoices?|si)\b", "Sales Invoice"),
        (r"\b(?:[p]?urchase\s*invoices?|pi)\b", "Purchase Invoice"),
        (r"\b(?:delivery\s*notes?|dn)\b", "Delivery Note"),
        (r"\b(?:[p]?urchase\s*receipts?|pr)\b", "Purchase Receipt"),
        (r"\bstock\s*entr(?:y|ies)\b", "Stock Entry"),
        (r"\bpayment\s*entr(?:y|ies)\b", "Payment Entry"),
        (r"\bjournal\s*entr(?:y|ies)\b", "Journal Entry"),
        (r"\bquotations?\b", "Quotation"),
        (r"\bleads?\b", "Lead"),
        (r"\bopportunit(?:y|ies)\b", "Opportunity"),
        (r"\bemployees?\b", "Employee"),
        (r"\btasks?\b", "Task"),
        (r"\bprojects?\b", "Project"),
        (r"\bnotes?\b", "Note"),
        (r"\bcompan(?:y|ies)\b", "Company"),
        (r"\busers?\b", "User"),
        (r"\bcustomers?\b", "Customer"),
        (r"\bsuppliers?\b", "Supplier"),
        (r"\bitems?\b", "Item"),
    ]

    matched = []
    for pattern, dt in common_doctypes:
        # Avoid treating "users" as DocType User when used as concurrency metric (e.g. 15 users)
        if dt == "User" and re.search(r"\b\d+\s*(?:virtual\s*)?(?:concurrent\s*)?users?\b", prompt_lower):
            continue

        # Ignore master entities if they are merely referenced with 'with/for/and' in context of a transaction
        if dt in ("Customer", "Supplier", "Item"):
            if re.search(rf"\b(?:with|for|has|and)\s+(?:\w+\s+)?{pattern}", prompt_lower):
                continue
            if not re.search(rf"\b(?:create|insert|new|simulate|test)\b.*{pattern}", prompt_lower) and matched:
                continue

        if re.search(pattern, prompt_lower):
            if dt not in matched:
                matched.append(dt)

    if not matched:
        try:
            all_dts = frappe.get_all("DocType", filters={"istable": 0}, fields=["name"])
            for d in all_dts:
                name_lower = d.name.lower()
                if re.search(rf"\b{re.escape(name_lower)}\b", prompt_lower):
                    if d.name not in matched:
                        matched.append(d.name)
        except Exception:
            pass

    return matched if matched else ["Sales Order"]


def _detect_target_doctype(prompt_lower: str) -> str:
    """Identify the primary target DocType from natural language prompt."""
    return _detect_target_doctypes(prompt_lower)[0]


def _build_schema_driven_plan(
    prompt: str,
    doctype_names: List[str] | str,
    vus: int,
    ramp_up: int,
    duration_sec: int,
    think_time: float,
    profile: str,
) -> Dict[str, Any]:
    """Introspects DocType schema, generates valid payloads, and sequences JMeter samplers."""
    if isinstance(doctype_names, str):
        doctype_names = [doctype_names]

    doctypes_title = " & ".join(doctype_names)
    title = f"AI Generated: {vus} Users {doctypes_title} Concurrency"

    # Determine primary HTTP method (POST for create/insert, GET for read/browse)
    is_read_only = bool(re.search(r"\b(read|query|fetch|browse|search|get)\b", prompt.lower()) and
                        not re.search(r"\b(create|insert|new|submit|post|make)\b", prompt.lower()))

    samplers = []

    # Step 1: Authentication Session Verification
    samplers.append({
        "id": "step_auth_ping",
        "name": "Auth Session Check",
        "method": "GET",
        "endpoint": "/api/method/frappe.auth.get_logged_user",
        "payload": "{}",
        "headers": '{"Content-Type": "application/json"}',
        "extract_variable": "",
        "expected_status": 200,
        "max_latency_ms": 1000,
    })

    all_mandatory = []
    all_child_tables = []
    primary_payload = {}

    for dt in doctype_names:
        dt_snake = frappe.scrub(dt)
        payload, mandatory_fields, child_tables = _introspect_and_generate_payload(dt, prompt)
        if not primary_payload:
            primary_payload = payload
        all_mandatory.extend(mandatory_fields)
        all_child_tables.extend(child_tables)

        if is_read_only:
            samplers.append({
                "id": f"step_query_{dt_snake}",
                "name": f"Query {dt} Registry",
                "method": "GET",
                "endpoint": f"/api/resource/{dt}?fields=[\"name\",\"creation\",\"modified\"]&limit_page_length=20",
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "data[0].name",
                "variable_name": f"{dt_snake}_name",
                "expected_status": 200,
                "max_latency_ms": 2000,
            })
        else:
            samplers.append({
                "id": f"step_create_{dt_snake}",
                "name": f"Create {dt} (POST)",
                "method": "POST",
                "endpoint": f"/api/resource/{dt}",
                "payload": json.dumps(payload, indent=2),
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "data.name",
                "variable_name": f"{dt_snake}_id",
                "expected_status": 200,
                "max_latency_ms": 4000,
            })
            samplers.append({
                "id": f"step_verify_{dt_snake}",
                "name": f"Verify Created {dt} (GET)",
                "method": "GET",
                "endpoint": f"/api/resource/{dt}/{{{{{dt_snake}_id}}}}",
                "payload": "{}",
                "headers": '{"Content-Type": "application/json"}',
                "extract_variable": "",
                "expected_status": 200,
                "max_latency_ms": 1500,
            })

    result = {
        "title": title,
        "connection_name": "Local Bench (pp.localhost)",
        "ai_prompt": prompt,
        "engine_used": "Built-in Intelligent Schema Engine (Live Introspection)",
        "introspected_doctype": doctype_names[0],
        "introspected_endpoint": f"/api/resource/{doctype_names[0]}",
        "introspected_mandatory_fields": all_mandatory,
        "introspected_child_tables": all_child_tables,
        "generated_payload": primary_payload,
        "correlation_variable": f"{frappe.scrub(doctype_names[0])}_id",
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
    # Wrap shallow copy as plan for backward and forward compatibility without circular reference
    plan_copy = dict(result)
    result["plan"] = plan_copy
    return result


def _introspect_and_generate_payload(doctype_name: str, prompt: str) -> tuple[Dict[str, Any], List[str], List[Dict[str, Any]]]:
    """Inspects Frappe metadata, reads real database values, and builds a realistic JSON payload."""
    payload: Dict[str, Any] = {}
    mandatory_fields: List[str] = []
    child_tables: List[Dict[str, Any]] = []

    try:
        meta = frappe.get_meta(doctype_name)
    except Exception:
        # Fallback generic payload
        return ({"name": "TEST-001"}, ["name"], [])

    # Find real company from DB
    default_company = "Pre production Setup"
    try:
        db_comp = frappe.db.get_value("Company", {}, "name")
        if db_comp:
            default_company = db_comp
    except Exception:
        pass

    if meta.has_field("company"):
        payload["company"] = default_company

    # Find real currency from DB or Company
    default_currency = "USD"
    try:
        comp_curr = frappe.db.get_value("Company", default_company, "default_currency")
        if comp_curr:
            default_currency = comp_curr
    except Exception:
        pass

    # Find real customer from DB
    default_customer = "Test Customer"
    try:
        db_cust = frappe.db.get_value("Customer", {}, "name")
        if db_cust:
            default_customer = db_cust
    except Exception:
        pass

    # Find real supplier from DB
    default_supplier = "Test Supplier"
    try:
        db_supp = frappe.db.get_value("Supplier", {}, "name")
        if db_supp:
            default_supplier = db_supp
    except Exception:
        pass

    # Find real item from DB
    default_item = "TEST-ITEM-01"
    try:
        db_item = frappe.db.get_value("Item", {}, "name")
        if db_item:
            default_item = db_item
    except Exception:
        pass

    # Extract user prompt overrides (e.g. qty, title, subject)
    prompt_lower = prompt.lower()
    custom_qty = 1
    qty_match = re.search(r"(\d+)\s*(?:items?|units?|qty|quantities?)", prompt_lower)
    if qty_match:
        custom_qty = max(1, int(qty_match.group(1)))

    # Process all fields in Meta
    for f in meta.fields:
        if f.fieldname in payload or f.fieldtype in ["Section Break", "Column Break", "Tab Break", "HTML", "Button", "Fold"]:
            continue

        if f.reqd:
            mandatory_fields.append(f.fieldname)

            if f.fieldtype == "Link":
                # Introspect Link Target
                if f.options == "Company":
                    payload[f.fieldname] = default_company
                elif f.options == "Customer":
                    payload[f.fieldname] = default_customer
                elif f.options == "Supplier":
                    payload[f.fieldname] = default_supplier
                elif f.options == "Item":
                    payload[f.fieldname] = default_item
                elif f.options == "Currency":
                    payload[f.fieldname] = default_currency
                else:
                    db_val = None
                    try:
                        db_val = frappe.db.get_value(f.options, {}, "name")
                    except Exception:
                        pass
                    payload[f.fieldname] = db_val or f"Test {f.options}"

            elif f.fieldtype in ["Date", "Datetime"]:
                payload[f.fieldname] = today()
            elif f.fieldtype in ["Currency", "Float"]:
                payload[f.fieldname] = 100.0 if "rate" not in f.fieldname else 250.0
            elif f.fieldtype in ["Int"]:
                payload[f.fieldname] = custom_qty if "qty" in f.fieldname else 1
            elif f.fieldtype == "Select":
                opts = [o.strip() for o in (f.options or "").split("\n") if o.strip()]
                payload[f.fieldname] = opts[0] if opts else ""
            elif f.fieldtype == "Table":
                # Introspect Child Table
                child_meta = frappe.get_meta(f.options)
                child_row: Dict[str, Any] = {}
                child_mand = []

                for cf in child_meta.fields:
                    if cf.reqd:
                        child_mand.append(cf.fieldname)
                        if cf.fieldtype == "Link":
                            if cf.options == "Item":
                                child_row[cf.fieldname] = default_item
                            elif cf.options == "UOM":
                                child_row[cf.fieldname] = "Nos"
                            else:
                                c_val = None
                                try:
                                    c_val = frappe.db.get_value(cf.options, {}, "name")
                                except Exception:
                                    pass
                                child_row[cf.fieldname] = c_val or f"TEST-{cf.options.upper()}"
                        elif cf.fieldtype in ["Currency", "Float"]:
                            child_row[cf.fieldname] = 150.0 if "rate" in cf.fieldname else float(custom_qty)
                        elif cf.fieldtype == "Int":
                            child_row[cf.fieldname] = custom_qty if "qty" in cf.fieldname else 1
                        elif cf.fieldtype in ["Date", "Datetime"]:
                            child_row[cf.fieldname] = add_days(today(), 7) if "delivery" in cf.fieldname or "schedule" in cf.fieldname else today()
                        else:
                            child_row[cf.fieldname] = f"Sample {cf.label or cf.fieldname}"

                payload[f.fieldname] = [child_row]
                child_tables.append({
                    "fieldname": f.fieldname,
                    "doctype": f.options,
                    "mandatory_fields": child_mand,
                })
            elif f.fieldtype == "Check":
                payload[f.fieldname] = 0
            else:
                payload[f.fieldname] = f"Test {f.label or f.fieldname}"

    # Contextual enhancements for common DocTypes
    if doctype_name == "Sales Order":
        payload["customer"] = default_customer
        payload["delivery_date"] = add_days(today(), 14)
        if "items" not in payload:
            payload["items"] = [{"item_code": default_item, "qty": custom_qty, "rate": 200.0}]
    elif doctype_name == "Purchase Order":
        payload["supplier"] = default_supplier
        payload["transaction_date"] = today()
        if "items" not in payload:
            payload["items"] = [{"item_code": default_item, "qty": custom_qty, "rate": 180.0, "schedule_date": add_days(today(), 7)}]
    elif doctype_name == "Quotation":
        payload["party_name"] = default_customer
        payload["quotation_to"] = "Customer"
        payload["transaction_date"] = today()
        if "items" not in payload:
            payload["items"] = [{"item_code": default_item, "qty": custom_qty, "rate": 190.0}]
    elif doctype_name == "Customer":
        payload["customer_name"] = f"Test Customer {frappe.utils.random_string(4)}"
        payload["customer_type"] = "Company"
    elif doctype_name == "Lead":
        payload["lead_name"] = f"Lead {frappe.utils.random_string(4)}"
        payload["status"] = "Open"
    elif doctype_name == "Task":
        payload["subject"] = f"Performance Test Task - {today()}"
        payload["status"] = "Open"
    elif doctype_name == "Note":
        payload["title"] = f"Test Note - {today()}"
        payload["content"] = "Automated load testing payload"

    return payload, mandatory_fields, child_tables


def _try_external_llm_plan(
    prompt: str,
    doctype_name: str,
    vus: int,
    ramp_up: int,
    duration_sec: int,
    think_time: float,
    profile: str,
) -> Optional[Dict[str, Any]]:
    """Invokes external LLM (Anthropic, OpenAI, or Gemini) if API keys are configured."""
    api_key = os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("OPENAI_API_KEY") or os.environ.get("GEMINI_API_KEY")
    provider = "Built-in"
    model = ""
    base_url = ""

    # Check PerfProof Settings in DB
    try:
        settings = frappe.get_single("PerfProof Settings")
        if settings.ai_api_key:
            api_key = settings.ai_api_key
            provider = settings.ai_provider or "Anthropic"
            model = settings.ai_model or ""
            base_url = settings.ai_base_url or ""
    except Exception:
        pass

    if not api_key or api_key == "••••••••••••":
        return None

    import requests

    system_instruction = (
        "You are an expert ERPNext and Apache JMeter performance testing engineer. "
        "The user will describe a load testing requirement. You must respond ONLY with a valid JSON object matching "
        "the following structure:\n"
        "{\n"
        '  "title": "Title of test plan",\n'
        '  "thread_group": {\n'
        f'    "virtual_users": {vus},\n'
        f'    "ramp_up_sec": {ramp_up},\n'
        f'    "duration_sec": {duration_sec},\n'
        '    "iterations": 2,\n'
        f'    "think_time_sec": {think_time},\n'
        f'    "concurrency_profile": "{profile}"\n'
        "  },\n"
        '  "samplers": [\n'
        "    {\n"
        '      "id": "step_1",\n'
        '      "name": "Step Name",\n'
        '      "method": "POST",\n'
        f'      "endpoint": "/api/resource/{doctype_name}",\n'
        '      "payload": "{\\"field\\": \\"value\\"}",\n'
        '      "headers": "{\\"Content-Type\\": \\"application/json\\"}",\n'
        f'      "extract_variable": "data.name",\n'
        f'      "variable_name": "{frappe.scrub(doctype_name)}_id",\n'
        '      "expected_status": 200,\n'
        '      "max_latency_ms": 3000\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    try:
        if "anthropic" in provider.lower() or os.environ.get("ANTHROPIC_API_KEY"):
            resp = requests.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": model or "claude-3-5-sonnet-20241022",
                    "max_tokens": 2048,
                    "system": system_instruction,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=12,
            )
            if resp.status_code == 200:
                data = resp.json()
                text = data["content"][0]["text"]
                parsed = json.loads(re.search(r"\{.*\}", text, re.DOTALL).group(0))
                parsed["engine_used"] = f"Anthropic LLM ({model or 'Claude'})"
                parsed["connection_name"] = "Local Bench (pp.localhost)"
                parsed["ai_prompt"] = prompt
                parsed["introspected_doctype"] = doctype_name
                return parsed

        elif "openai" in provider.lower() or os.environ.get("OPENAI_API_KEY") or base_url:
            url = f"{base_url.rstrip('/')}/chat/completions" if base_url else "https://api.openai.com/v1/chat/completions"
            resp = requests.post(
                url,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model or "gpt-4o",
                    "messages": [
                        {"role": "system", "content": system_instruction},
                        {"role": "user", "content": prompt},
                    ],
                    "response_format": {"type": "json_object"},
                },
                timeout=12,
            )
            if resp.status_code == 200:
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                parsed = json.loads(text)
                parsed["engine_used"] = f"OpenAI LLM ({model or 'GPT'})"
                parsed["connection_name"] = "Local Bench (pp.localhost)"
                parsed["ai_prompt"] = prompt
                parsed["introspected_doctype"] = doctype_name
                return parsed
    except Exception as e:
        frappe.logger("perfproof").warn(f"External LLM invocation failed, falling back to schema engine: {e}")

    return None
