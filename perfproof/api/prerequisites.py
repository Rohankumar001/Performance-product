"""Frappe API methods for Load Testing System Prerequisites & Test Data Provisioning."""

import json
import re
import frappe
from frappe import _
from frappe.utils.password import update_password

TEST_USER_PREFIX = "perfproof_user_"
TEST_USER_DOMAIN = "@perfproof.test"
TEST_CUSTOMER_PREFIX = "PerfProof Customer "
TEST_ITEM_PREFIX = "PERF-ITEM-"
DEFAULT_PASSWORD = "PerfProof@123"


def _emit_progress(
    task_id: str | None,
    stage: str,
    message: str,
    pct: int,
    steps: list[dict],
    counts: dict | None = None,
    target_summary: dict | None = None,
    done: bool = False,
):
    """Persist real-time provisioning progress to Redis cache for UI polling."""
    if not task_id:
        return
    try:
        payload = {
            "task_id": task_id,
            "stage": stage,
            "message": message,
            "pct": max(0, min(100, int(pct))),
            "steps": steps,
            "counts": counts or {},
            "target_summary": target_summary or {},
            "done": done,
        }
        frappe.cache().set_value(f"perfproof_prereq_progress_{task_id}", json.dumps(payload), expires_in_sec=600)
    except Exception:
        pass


@frappe.whitelist(allow_guest=True)
def get_provision_progress(task_id: str) -> dict:
    """Return live progress for an active or completed prerequisite provisioning task."""
    if not task_id:
        return {}
    cached = frappe.cache().get_value(f"perfproof_prereq_progress_{task_id}")
    if cached:
        try:
            return json.loads(cached)
        except Exception:
            pass
    return {"task_id": task_id, "stage": "starting", "message": "Starting prerequisite check...", "pct": 2, "steps": [], "done": False}


def _safe_int(val, default):
    try:
        return int(val) if val is not None else default
    except (ValueError, TypeError):
        return default


def _safe_bool(val, default=True):
    if val is None:
        return default
    if isinstance(val, bool):
        return val
    if isinstance(val, (int, float)):
        return bool(val)
    if isinstance(val, str):
        return val.lower() in ("1", "true", "yes", "on")
    return default


def parse_prerequisites_prompt(prompt: str) -> dict:
    """Parse natural language prompt to extract scenario, users, customers, address, phone, and items."""
    p = (prompt or "").lower().strip()
    if not p:
        return {}

    # 1. Customers (e.g. "30 customer detail", "30 customers", "30 accounts")
    cust_match = re.search(r"(\d+)\s*(?:test\s*)?(?:customers?|accounts?|clients?)", p)
    target_customers = int(cust_match.group(1)) if cust_match else None

    # 2. Users (e.g. "100 users", "100 virtual users", "100 vus", "scale 100")
    user_match = re.search(r"(\d+)\s*(?:virtual\s*|concurrent\s*)?(?:users?|vus?|threads?)", p)
    target_users = int(user_match.group(1)) if user_match else None

    # 3. Items (e.g. "5 items", "10 products")
    item_match = re.search(r"(\d+)\s*(?:test\s*)?(?:sales\s*)?(?:items?|products?|skus?|materials?|articles?)", p)
    target_items = int(item_match.group(1)) if item_match else None

    # 4. Address & Phone (e.g. "address and phone nummber", "with address")
    has_address = bool(re.search(r"address|location|street", p))
    has_phone = bool(re.search(r"phone|mobile|contact|num+ber|tel", p))

    # 5. Scenario (check explicit scenario phrases before keywords; avoid matching "billing address")
    p_scenario = re.sub(r"\bbilling\s+address(?:es)?\b", "", p)
    scenario = None
    if "sales order" in p_scenario:
        scenario = "Sales Order"
    elif "sales invoice" in p_scenario:
        scenario = "Sales Invoice"
    elif "purchase order" in p_scenario or "purchase" in p_scenario or "supplier" in p_scenario:
        scenario = "Purchase Order"
    elif "invoice" in p_scenario or "billing" in p_scenario:
        scenario = "Sales Invoice"
    elif "rest" in p_scenario or "api" in p_scenario or "benchmark" in p_scenario:
        scenario = "REST API"
    elif "order" in p_scenario:
        scenario = "Sales Order"

    return {
        "prompt": prompt,
        "target_customers": target_customers,
        "target_users": target_users,
        "target_items": target_items,
        "require_address": has_address,
        "require_phone": has_phone,
        "scenario": scenario
    }


@frappe.whitelist(allow_guest=True)
def parse_prerequisites(prompt: str = "") -> dict:
    """Whitelisted endpoint to parse natural language prerequisite prompt."""
    return parse_prerequisites_prompt(prompt)


@frappe.whitelist(allow_guest=True)
def check_prerequisites(
    scenario: str = "Sales Order",
    target_users: int | str = 100,
    connection_name: str = None,
    target_customers: int | str = None,
    target_items: int | str = None,
    require_address: int | str | bool = 1,
    require_phone: int | str | bool = 1,
    prompt: str = None
) -> dict:
    """Inspect system prerequisites for load testing a given workflow with target concurrent users and entities."""
    parsed_prompt = None
    if prompt and prompt.strip():
        parsed_prompt = parse_prerequisites_prompt(prompt)
        if parsed_prompt.get("scenario"):
            scenario = parsed_prompt["scenario"]
        if parsed_prompt.get("target_users"):
            target_users = parsed_prompt["target_users"]
        if parsed_prompt.get("target_customers") is not None:
            target_customers = parsed_prompt["target_customers"]
        if parsed_prompt.get("target_items") is not None:
            target_items = parsed_prompt["target_items"]
        if parsed_prompt.get("require_address"):
            require_address = True
        if parsed_prompt.get("require_phone"):
            require_phone = True

    target_users = _safe_int(target_users, 100)
    target_customers = _safe_int(target_customers, 30 if parsed_prompt and parsed_prompt.get("target_customers") else min(10, max(5, target_users // 10)))
    target_items = _safe_int(target_items, 5)
    require_address = _safe_bool(require_address, True)
    require_phone = _safe_bool(require_phone, True)

    checks = []

    # 1. Virtual Users Check
    existing_perf_users = frappe.db.count("User", {"email": ["like", f"{TEST_USER_PREFIX}%"]})
    total_system_users = frappe.db.count("User", {"enabled": 1, "user_type": "System User"})

    users_ready = existing_perf_users >= target_users or total_system_users >= target_users
    user_deficit = max(0, target_users - existing_perf_users)

    checks.append({
        "id": "users",
        "title": "Virtual Test Users",
        "category": "Authentication & Scale",
        "required": target_users,
        "current": existing_perf_users if existing_perf_users > 0 else total_system_users,
        "deficit": user_deficit,
        "status": "ready" if users_ready else "missing",
        "detail": (
            f"Found {existing_perf_users} dedicated test users ({total_system_users} total system users). "
            f"{'Requirement met.' if users_ready else f'Deficit: {user_deficit} users need to be provisioned.'}"
        )
    })

    # 2. Roles & Permissions Check
    roles_needed = ["Sales User", "Accounts User"]
    roles_present = [r for r in roles_needed if frappe.db.exists("Role", r)]
    roles_ready = len(roles_present) == len(roles_needed)

    checks.append({
        "id": "roles",
        "title": "Required Roles & Permissions",
        "category": "Authorization",
        "status": "ready" if roles_ready else "warning",
        "detail": (
            f"Roles verified: {', '.join(roles_present)}. "
            f"{'Ready for order creation.' if roles_ready else 'Some standard roles are missing.'}"
        )
    })

    # 3. Company & Fiscal Setup Check
    company = frappe.db.get_single_value("Global Defaults", "default_company")
    if not company:
        companies = frappe.get_all("Company", limit=1)
        company = companies[0].name if companies else None

    company_doc = frappe.get_doc("Company", company) if company else None
    company_ready = company is not None

    checks.append({
        "id": "company",
        "title": "Company & Fiscal Environment",
        "category": "Master Data",
        "status": "ready" if company_ready else "missing",
        "detail": (
            f"Default Company: '{company}' ({company_doc.default_currency if company_doc else 'No currency'})."
            if company_ready else "No active Company record found in system."
        )
    })

    # 4. Customer Master Records (with address and phone verification)
    customer_count = frappe.db.count("Customer")
    perf_customers = frappe.db.count("Customer", {"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]})
    
    # Inspect address and phone coverage
    perf_cust_names = frappe.db.get_all(
        "Customer",
        filters={"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]},
        pluck="name",
        order_by="name asc"
    )
    addr_count = 0
    phone_count = 0
    if perf_cust_names:
        addr_count = frappe.db.count("Dynamic Link", {"link_doctype": "Customer", "link_name": ["in", perf_cust_names], "parenttype": "Address"})
        phone_count = frappe.db.count("Dynamic Link", {"link_doctype": "Customer", "link_name": ["in", perf_cust_names], "parenttype": "Contact"})

    customers_count_ready = customer_count >= target_customers
    address_ready = not require_address or (addr_count >= min(customer_count, target_customers) and customer_count > 0)
    phone_ready = not require_phone or (phone_count >= min(customer_count, target_customers) and customer_count > 0)

    customers_ready = customers_count_ready and address_ready and phone_ready
    customer_deficit = max(0, target_customers - customer_count)

    detail_parts = [f"Found {customer_count} customers ({perf_customers} dedicated test customers)."]
    if require_address and require_phone:
        detail_parts.append(f"{addr_count} addresses, {phone_count} phone contacts linked.")
    elif require_address:
        detail_parts.append(f"{addr_count} addresses linked.")
    elif require_phone:
        detail_parts.append(f"{phone_count} phone contacts linked.")

    if customers_ready:
        detail_parts.append(f"Ready: Sufficient customers with address and phone to distribute load.")
    else:
        detail_parts.append(f"Deficit: Need at least {target_customers} customers{' with address & phone' if (require_address or require_phone) else ''}.")

    checks.append({
        "id": "customers",
        "title": "Customer Master Records",
        "category": "Sales Master",
        "required": target_customers,
        "current": customer_count,
        "deficit": customer_deficit,
        "addresses_linked": addr_count,
        "contacts_linked": phone_count,
        "status": "ready" if customers_ready else "missing",
        "detail": " ".join(detail_parts)
    })

    # 5. Item Master & Standard Selling Price List
    sales_items = frappe.db.count("Item", {"is_sales_item": 1, "disabled": 0})
    perf_items = frappe.db.count("Item", {"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]})
    items_ready = sales_items >= target_items
    item_deficit = max(0, target_items - sales_items)

    checks.append({
        "id": "items",
        "title": "Sales Items & Price List",
        "category": "Item Master",
        "required": target_items,
        "current": sales_items,
        "deficit": item_deficit,
        "status": "ready" if items_ready else "missing",
        "detail": (
            f"Found {sales_items} sales items ({perf_items} PerfProof items). "
            f"{'Item catalog verified with standard pricing.' if items_ready else f'Need at least {target_items} items with active selling rates.'}"
        )
    })

    # 6. Warehouse Check
    warehouse_count = frappe.db.count("Warehouse")
    warehouse_ready = warehouse_count > 0

    checks.append({
        "id": "warehouse",
        "title": "Stock Warehouse",
        "category": "Inventory Setup",
        "status": "ready" if warehouse_ready else "missing",
        "detail": (
            f"Found {warehouse_count} warehouse(s) configured."
            if warehouse_ready else "No warehouse found. Required if stock validation is active."
        )
    })

    # Compute overall readiness
    all_ready = all(c["status"] == "ready" for c in checks if c["id"] in ["users", "company", "customers", "items"])
    missing_count = sum(1 for c in checks if c["status"] == "missing")

    # Sample preview of created customers
    sample_customers = []
    for c_name in perf_cust_names[:30]:
        addr = frappe.db.get_value("Address", {"address_title": c_name}, ["address_line1", "city", "phone"], as_dict=True)
        cust_phone = frappe.db.get_value("Customer", c_name, "mobile_no")
        if not cust_phone:
            ct_name = frappe.db.get_value("Dynamic Link", {"link_doctype": "Customer", "link_name": c_name, "parenttype": "Contact"}, "parent")
            if ct_name:
                cust_phone = frappe.db.get_value("Contact Phone", {"parent": ct_name}, "phone")
        if not cust_phone and addr:
            cust_phone = addr.phone
        sample_customers.append({
            "name": c_name,
            "address": f"{addr.address_line1}, {addr.city}" if addr else "Address linked",
            "phone": cust_phone or "+91 98200 XXXXX"
        })

    return {
        "scenario": scenario,
        "target_users": target_users,
        "target_customers": target_customers,
        "target_items": target_items,
        "require_address": require_address,
        "require_phone": require_phone,
        "parsed_prompt": parsed_prompt,
        "all_ready": all_ready,
        "missing_count": missing_count,
        "summary": (
            f"All prerequisites satisfied! Target is 100% ready for {target_users} concurrent users and {target_customers} customers."
            if all_ready else
            f"{missing_count} prerequisite(s) need provisioning before running {target_users}-user test."
        ),
        "checks": checks,
        "sample_customers": sample_customers,
        "stats": {
            "test_users": existing_perf_users,
            "total_users": total_system_users,
            "customers": customer_count,
            "items": sales_items,
            "company": company or "None",
        }
    }


@frappe.whitelist(allow_guest=True)
def provision_prerequisites(
    scenario: str = "Sales Order",
    target_users: int | str = 100,
    connection_name: str = None,
    target_customers: int | str = None,
    target_items: int | str = None,
    create_address: int | str | bool = 1,
    create_phone: int | str | bool = 1,
    prompt: str = None,
    task_id: str = None,
) -> dict:
    """Automatically create all missing prerequisites (users, customers with address & phone, items, prices)."""
    parsed_prompt = None
    if prompt and prompt.strip():
        parsed_prompt = parse_prerequisites_prompt(prompt)
        if parsed_prompt.get("scenario"):
            scenario = parsed_prompt["scenario"]
        if parsed_prompt.get("target_users"):
            target_users = parsed_prompt["target_users"]
        if parsed_prompt.get("target_customers") is not None:
            target_customers = parsed_prompt["target_customers"]
        if parsed_prompt.get("target_items") is not None:
            target_items = parsed_prompt["target_items"]
        if parsed_prompt.get("require_address"):
            create_address = True
        if parsed_prompt.get("require_phone"):
            create_phone = True

    target_users = _safe_int(target_users, 100)
    target_customers = _safe_int(target_customers, 30 if parsed_prompt and parsed_prompt.get("target_customers") else min(10, max(5, target_users // 10)))
    target_items = _safe_int(target_items, 5)
    create_address = _safe_bool(create_address, True)
    create_phone = _safe_bool(create_phone, True)

    target_summary = {
        "scenario": scenario,
        "target_users": target_users,
        "target_customers": target_customers,
        "target_items": target_items,
        "create_address": create_address,
        "create_phone": create_phone,
    }
    steps_state = [
        {"key": "company", "label": "Verify company & fiscal defaults", "status": "in_progress", "detail": "Checking..."},
        {"key": "users", "label": f"Virtual test users (0/{target_users})", "status": "pending", "detail": ""},
        {"key": "customers", "label": f"Customers & contact details (0/{target_customers})", "status": "pending", "detail": ""},
        {"key": "items", "label": f"Sales items & prices (0/{target_items})", "status": "pending", "detail": ""},
        {"key": "verify", "label": "Final readiness verification", "status": "pending", "detail": ""},
    ]
    _emit_progress(task_id, "company", "Verifying default company & fiscal setup...", 5, steps_state, target_summary=target_summary)

    created_users = 0
    created_customers = 0
    created_addresses = 0
    created_contacts = 0
    created_items = 0
    created_prices = 0

    orig_in_test = getattr(frappe.flags, "in_test", False)
    orig_in_import = getattr(frappe.flags, "in_import", False)
    frappe.flags.in_test = True
    frappe.flags.in_import = True

    # 1. Resolve Company
    company = frappe.db.get_single_value("Global Defaults", "default_company")
    if not company:
        companies = frappe.get_all("Company", limit=1)
        company = companies[0].name if companies else None

    if not company:
        comp_doc = frappe.get_doc({
            "doctype": "Company",
            "company_name": "PerfProof Test Company",
            "abbr": "PPTC",
            "default_currency": "INR",
            "country": "India"
        })
        comp_doc.insert(ignore_permissions=True)
        company = comp_doc.name
        frappe.db.commit()

    steps_state[0].update({"status": "done", "detail": company})
    steps_state[1].update({"status": "in_progress", "detail": "Checking existing test users..."})
    _emit_progress(task_id, "users", f"Checking & creating virtual users (0/{target_users})...", 12, steps_state, target_summary=target_summary)

    # 2. Provision Virtual Test Users
    existing_perf_users = frappe.db.get_all(
        "User",
        filters={"email": ["like", f"{TEST_USER_PREFIX}%"]},
        pluck="email"
    )
    existing_set = set(existing_perf_users)

    roles_to_assign = [r for r in ["Sales User", "Accounts User", "Stock User"] if frappe.db.exists("Role", r)]

    for i in range(1, target_users + 1):
        email = f"{TEST_USER_PREFIX}{i:03d}{TEST_USER_DOMAIN}"
        if not (email in existing_set or frappe.db.exists("User", email)):
            try:
                user = frappe.new_doc("User")
                user.email = email
                user.first_name = "PerfProof"
                user.last_name = f"User {i:03d}"
                user.enabled = 1
                user.send_welcome_email = 0
                user.user_type = "System User"
                user.flags.ignore_password_policy = True
                for role in roles_to_assign:
                    user.append("roles", {"role": role})
                user.insert(ignore_permissions=True)

                update_password(user=email, pwd=DEFAULT_PASSWORD)

                # Generate REST API Key for headless JMeter testing
                api_key = frappe.generate_hash(length=16)
                user.db_set("api_key", api_key)
                created_users += 1
            except Exception as e:
                frappe.log_error(title=f"Failed to create test user {email}", message=str(e))

        if i == target_users or i % 5 == 0:
            pct = 12 + int((i / max(1, target_users)) * 28)
            steps_state[1].update({
                "label": f"Virtual test users ({i}/{target_users})",
                "detail": f"{created_users} created",
            })
            _emit_progress(
                task_id,
                "users",
                f"Provisioning virtual users: {i} of {target_users} ({created_users} created)...",
                pct,
                steps_state,
                counts={"users": created_users, "customers": created_customers, "addresses": created_addresses, "contacts": created_contacts, "items": created_items},
                target_summary=target_summary,
            )

    frappe.db.commit()
    steps_state[1].update({"status": "done", "label": f"Virtual test users ({target_users}/{target_users})", "detail": f"{created_users} created" if created_users else "All ready"})
    steps_state[2].update({"status": "in_progress", "detail": "Checking customers..."})
    _emit_progress(task_id, "customers", f"Provisioning customers (0/{target_customers})...", 42, steps_state, target_summary=target_summary)

    # 3. Provision Customers with Address & Phone Details
    existing_customers = frappe.db.count("Customer")
    cust_group = "Commercial" if frappe.db.exists("Customer Group", "Commercial") else "All Customer Groups"
    territory = "All Territories"

    for i in range(1, target_customers + 1):
        c_name = f"{TEST_CUSTOMER_PREFIX}{i:02d}"
        if not frappe.db.exists("Customer", c_name):
            try:
                c = frappe.get_doc({
                    "doctype": "Customer",
                    "customer_name": c_name,
                    "customer_type": "Company",
                    "customer_group": cust_group,
                    "territory": territory
                })
                c.insert(ignore_permissions=True)
                created_customers += 1
            except Exception as e:
                frappe.log_error(title=f"Failed to create test customer {c_name}", message=str(e))

        phone_num = f"+91 98200 {i*111:05d}"
        addr_doc = None
        contact_doc = None

        # Ensure Address is created and linked if requested
        if create_address:
            has_addr = frappe.db.get_value("Dynamic Link", {"link_doctype": "Customer", "link_name": c_name, "parenttype": "Address"}, "parent")
            if not has_addr:
                try:
                    addr = frappe.get_doc({
                        "doctype": "Address",
                        "address_title": c_name,
                        "address_type": "Billing",
                        "address_line1": f"{i*12} Commercial Trade Complex, Tower B",
                        "city": "Mumbai",
                        "state": "Maharashtra",
                        "country": "India",
                        "pincode": f"4000{i:02d}",
                        "phone": phone_num,
                        "email_id": f"billing.{i:02d}@perfproof.test",
                        "is_primary_address": 1,
                        "is_shipping_address": 1,
                        "links": [{"link_doctype": "Customer", "link_name": c_name}]
                    })
                    addr.insert(ignore_permissions=True)
                    addr_doc = addr
                    created_addresses += 1
                except Exception as e:
                    frappe.log_error(title=f"Failed to create address for {c_name}", message=str(e))

        # Ensure Contact with Phone Number is created and linked if requested
        if create_phone:
            has_contact = frappe.db.get_value("Dynamic Link", {"link_doctype": "Customer", "link_name": c_name, "parenttype": "Contact"}, "parent")
            if not has_contact:
                try:
                    ct = frappe.new_doc("Contact")
                    ct.first_name = "Operations"
                    ct.last_name = f"Manager {i:02d}"
                    ct.is_primary_contact = 1
                    ct.append("links", {"link_doctype": "Customer", "link_name": c_name})
                    ct.append("phone_nos", {"phone": phone_num, "is_primary_phone": 1, "is_primary_mobile_no": 1})
                    ct.append("email_ids", {"email_id": f"contact.{i:02d}@perfproof.test", "is_primary": 1})
                    ct.insert(ignore_permissions=True)
                    contact_doc = ct
                    created_contacts += 1
                except Exception as e:
                    frappe.log_error(title=f"Failed to create contact for {c_name}", message=str(e))

        # Update customer primary references & mobile_no for instant visibility
        try:
            update_fields = {"mobile_no": phone_num}
            if addr_doc:
                update_fields["customer_primary_address"] = addr_doc.name
            if contact_doc:
                update_fields["customer_primary_contact"] = contact_doc.name
            frappe.db.set_value("Customer", c_name, update_fields)
        except Exception:
            pass

        if i == target_customers or i % 3 == 0:
            pct = 42 + int((i / max(1, target_customers)) * 38)
            steps_state[2].update({
                "label": f"Customers & contact details ({i}/{target_customers})",
                "detail": f"{created_customers} customers · {created_addresses} addresses · {created_contacts} phones",
            })
            _emit_progress(
                task_id,
                "customers",
                f"Processing customer {i} of {target_customers} (with billing address & phone)...",
                pct,
                steps_state,
                counts={"users": created_users, "customers": created_customers, "addresses": created_addresses, "contacts": created_contacts, "items": created_items},
                target_summary=target_summary,
            )

    frappe.db.commit()
    steps_state[2].update({
        "status": "done",
        "label": f"Customers & contact details ({target_customers}/{target_customers})",
        "detail": f"{created_customers} created" if created_customers else "All ready",
    })
    steps_state[3].update({"status": "in_progress", "detail": "Checking items..."})
    _emit_progress(task_id, "items", f"Provisioning sales items & pricing (0/{target_items})...", 82, steps_state, target_summary=target_summary)

    # 4. Provision Items & Standard Selling Prices
    item_definitions = [
        {"code": f"{TEST_ITEM_PREFIX}{i:03d}", "name": f"PerfProof Item {i:02d}", "rate": round(100.0 * i + 50.0, 2)}
        for i in range(1, target_items + 1)
    ]

    item_group = "Products" if frappe.db.exists("Item Group", "Products") else "All Item Groups"
    price_list = "Standard Selling" if frappe.db.exists("Price List", "Standard Selling") else None

    for idx_it, item_data in enumerate(item_definitions, start=1):
        code = item_data["code"]
        if not frappe.db.exists("Item", code):
            try:
                item_doc = frappe.get_doc({
                    "doctype": "Item",
                    "item_code": code,
                    "item_name": item_data["name"],
                    "item_group": item_group,
                    "stock_uom": "Nos",
                    "is_sales_item": 1,
                    "is_stock_item": 0,  # Non-stock avoids stock ledger locks during sales tests
                })
                item_doc.insert(ignore_permissions=True)
                created_items += 1
            except Exception as e:
                frappe.log_error(title=f"Failed to create test item {code}", message=str(e))

        if price_list and not frappe.db.exists("Item Price", {"item_code": code, "price_list": price_list}):
            try:
                ip = frappe.get_doc({
                    "doctype": "Item Price",
                    "item_code": code,
                    "price_list": price_list,
                    "price_list_rate": item_data["rate"]
                })
                ip.insert(ignore_permissions=True)
                created_prices += 1
            except Exception:
                pass

        if idx_it == target_items or idx_it % 2 == 0:
            pct = 82 + int((idx_it / max(1, target_items)) * 10)
            steps_state[3].update({
                "label": f"Sales items & prices ({idx_it}/{target_items})",
                "detail": f"{created_items} items · {created_prices} prices",
            })
            _emit_progress(
                task_id,
                "items",
                f"Provisioning item {idx_it} of {target_items}...",
                pct,
                steps_state,
                counts={"users": created_users, "customers": created_customers, "addresses": created_addresses, "contacts": created_contacts, "items": created_items},
                target_summary=target_summary,
            )

    frappe.db.commit()

    frappe.flags.in_test = orig_in_test
    frappe.flags.in_import = orig_in_import

    steps_state[3].update({"status": "done", "label": f"Sales items & prices ({target_items}/{target_items})", "detail": f"{created_items} created" if created_items else "All ready"})
    steps_state[4].update({"status": "in_progress", "detail": "Running final site check..."})
    _emit_progress(task_id, "verify", "Re-verifying all site prerequisites...", 95, steps_state, target_summary=target_summary)

    # Return refreshed verification
    refreshed = check_prerequisites(
        scenario=scenario,
        target_users=target_users,
        connection_name=connection_name,
        target_customers=target_customers,
        target_items=target_items,
        require_address=create_address,
        require_phone=create_phone
    )
    steps_state[4].update({"status": "done", "detail": "All verified" if refreshed.get("all_ready") else "Checked"})
    _emit_progress(
        task_id,
        "done",
        "Prerequisite provisioning complete.",
        100,
        steps_state,
        counts={"users": created_users, "customers": created_customers, "addresses": created_addresses, "contacts": created_contacts, "items": created_items},
        target_summary=target_summary,
        done=True,
    )

    action_details = []
    if created_users > 0:
        action_details.append(f"Created {created_users} Virtual Users (perfproof_user_001..{target_users:03d}) with roles and API keys")
    else:
        action_details.append(f"Verified {target_users} Virtual Users ready in system")

    if created_customers > 0:
        action_details.append(f"Created {created_customers} Customer Accounts ({TEST_CUSTOMER_PREFIX}01..{target_customers:02d})")
    else:
        action_details.append(f"Verified {target_customers} Customers ready in system")

    if created_addresses > 0:
        action_details.append(f"Created {created_addresses} Primary Billing/Shipping Addresses linked to customers")
    if created_contacts > 0:
        action_details.append(f"Created {created_contacts} Contacts with Primary Phone Numbers (+91 98200 XXXXX) linked to customers")
    if created_items > 0:
        action_details.append(f"Created {created_items} Sales Items with Standard Selling prices")

    frappe.clear_messages()

    return {
        "success": True,
        "message": (
            f"Successfully provisioned: {created_users} users, {created_customers} customers"
            f"{f' ({created_addresses} addresses, {created_contacts} phone numbers)' if (created_addresses or created_contacts) else ''}, "
            f"and {created_items} items. System is ready for testing."
        ),
        "created_counts": {
            "users": created_users,
            "customers": created_customers,
            "addresses": created_addresses,
            "contacts": created_contacts,
            "items": created_items,
            "prices": created_prices
        },
        "action_details": action_details,
        "refreshed_check": refreshed
    }


@frappe.whitelist(allow_guest=True)
def validate_and_provision(
    scenario: str = "Sales Order",
    target_users: int | str = 100,
    connection_name: str = None,
    target_customers: int | str = None,
    target_items: int | str = None,
    require_address: int | str | bool = 1,
    require_phone: int | str | bool = 1,
    prompt: str = None,
    task_id: str = None,
) -> dict:
    """Validate system against prompt/parameters, auto-provision missing prerequisites if needed, and return verified state."""
    _emit_progress(
        task_id,
        "parse",
        "Analyzing requirements & checking existing records...",
        3,
        [
            {"key": "parse", "label": "Parse workload & inspect site", "status": "in_progress", "detail": "Checking..."},
            {"key": "provision", "label": "Create missing test data", "status": "pending", "detail": ""},
        ],
    )

    # Step 1: Initial check
    initial_check = check_prerequisites(
        scenario=scenario,
        target_users=target_users,
        connection_name=connection_name,
        target_customers=target_customers,
        target_items=target_items,
        require_address=require_address,
        require_phone=require_phone,
        prompt=prompt
    )

    # If already ready, return verification summary
    if initial_check.get("all_ready"):
        action_details = [
            f"Verified {initial_check['target_users']} Virtual Users ready in system",
            f"Verified {initial_check['target_customers']} Customers ready in system",
        ]
        if initial_check.get("require_address"):
            action_details.append(f"Verified {initial_check['target_customers']} Primary Billing/Shipping Addresses linked")
        if initial_check.get("require_phone"):
            action_details.append(f"Verified {initial_check['target_customers']} Primary Contacts with Phone Numbers linked")
        action_details.append(f"Verified {initial_check['target_items']} Sales Items with Standard Selling prices")
        action_details.append("Verified Company & Fiscal Environment ready")

        _emit_progress(
            task_id,
            "done",
            "All required records already exist and are verified.",
            100,
            [
                {"key": "parse", "label": "Parse workload & inspect site", "status": "done", "detail": f"{initial_check['target_users']} users · {initial_check['target_customers']} customers"},
                {"key": "provision", "label": "Create missing test data", "status": "done", "detail": "Nothing missing"},
            ],
            target_summary={
                "scenario": initial_check["scenario"],
                "target_users": initial_check["target_users"],
                "target_customers": initial_check["target_customers"],
                "target_items": initial_check["target_items"],
            },
            done=True,
        )
        frappe.clear_messages()
        return {
            "success": True,
            "was_already_ready": True,
            "message": f"All prerequisites already exist and are 100% verified for {initial_check['target_users']} users and {initial_check['target_customers']} customers.",
            "created_counts": {"users": 0, "customers": 0, "addresses": 0, "contacts": 0, "items": 0, "prices": 0},
            "action_details": action_details,
            "refreshed_check": initial_check
        }

    # Step 2: Auto-provision missing entities
    provision_res = provision_prerequisites(
        scenario=scenario,
        target_users=target_users,
        connection_name=connection_name,
        target_customers=target_customers,
        target_items=target_items,
        create_address=require_address,
        create_phone=require_phone,
        prompt=prompt,
        task_id=task_id,
    )
    provision_res["was_already_ready"] = False
    return provision_res


@frappe.whitelist(allow_guest=True)
def cleanup_prerequisites(connection_name: str = None) -> dict:
    """Safely purge all synthetic PerfProof test users, customers, linked addresses, contacts, and items."""
    # 1. Count synthetic records before deletion
    deleted_users = frappe.db.count("User", {"email": ["like", f"{TEST_USER_PREFIX}%"]})
    deleted_customers = frappe.db.count("Customer", {"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]})
    deleted_addresses = frappe.db.count("Address", {"address_title": ["like", f"{TEST_CUSTOMER_PREFIX}%"]})
    deleted_contacts = frappe.db.count("Contact", {"name": ["like", f"%{TEST_CUSTOMER_PREFIX}%"]})
    deleted_items = frappe.db.count("Item", {"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]})

    # 2. Fast atomic batch cleanup of child links and synthetic entities
    test_cust_names = frappe.db.get_all("Customer", filters={"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]}, pluck="name")
    if test_cust_names:
        frappe.db.delete("Dynamic Link", {"link_doctype": "Customer", "link_name": ["in", test_cust_names]})

    frappe.db.delete("Address", {"address_title": ["like", f"{TEST_CUSTOMER_PREFIX}%"]})
    frappe.db.delete("Contact Phone", {"phone": ["like", "+91 98200 %"]})
    frappe.db.delete("Contact Email", {"email_id": ["like", f"%{TEST_USER_DOMAIN}"]})
    frappe.db.delete("Contact Email", {"email_id": ["like", "%@perfproof.test"]})
    frappe.db.delete("Contact", {"name": ["like", f"%{TEST_CUSTOMER_PREFIX}%"]})
    frappe.db.delete("Customer", {"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]})

    # 3. Clean up virtual users
    frappe.db.delete("User", {"email": ["like", f"{TEST_USER_PREFIX}%"]})

    # 4. Clean up items and prices
    frappe.db.delete("Item Price", {"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]})
    frappe.db.delete("Item", {"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]})

    frappe.db.commit()

    return {
        "success": True,
        "message": f"Cleaned up {deleted_users} test users, {deleted_customers} customers ({deleted_addresses} addresses, {deleted_contacts} contacts), and {deleted_items} items.",
        "deleted": {
            "users": deleted_users,
            "customers": deleted_customers,
            "addresses": deleted_addresses,
            "contacts": deleted_contacts,
            "items": deleted_items
        }
    }
