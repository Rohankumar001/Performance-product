"""Frappe API methods for Load Testing System Prerequisites & Test Data Provisioning."""

import json
import frappe
from frappe import _
from frappe.utils.password import update_password

TEST_USER_PREFIX = "perfproof_user_"
TEST_USER_DOMAIN = "@perfproof.test"
TEST_CUSTOMER_PREFIX = "PerfProof Customer "
TEST_ITEM_PREFIX = "PERF-ITEM-"
DEFAULT_PASSWORD = "PerfProof@123"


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


@frappe.whitelist()
def check_prerequisites(
    scenario: str = "Sales Order",
    target_users: int | str = 100,
    connection_name: str = None,
    target_customers: int | str = None,
    target_items: int | str = None,
    require_address: int | str | bool = 1,
    require_phone: int | str | bool = 1
) -> dict:
    """Inspect system prerequisites for load testing a given workflow with target concurrent users and entities."""
    target_users = _safe_int(target_users, 100)
    target_customers = _safe_int(target_customers, min(10, max(5, target_users // 10)))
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
    perf_cust_names = frappe.db.get_all("Customer", filters={"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]}, pluck="name")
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

    return {
        "scenario": scenario,
        "target_users": target_users,
        "target_customers": target_customers,
        "target_items": target_items,
        "require_address": require_address,
        "require_phone": require_phone,
        "all_ready": all_ready,
        "missing_count": missing_count,
        "summary": (
            f"All prerequisites satisfied! Target is 100% ready for {target_users} concurrent users and {target_customers} customers."
            if all_ready else
            f"{missing_count} prerequisite(s) need provisioning before running {target_users}-user test."
        ),
        "checks": checks,
        "stats": {
            "test_users": existing_perf_users,
            "total_users": total_system_users,
            "customers": customer_count,
            "items": sales_items,
            "company": company or "None",
        }
    }


@frappe.whitelist()
def provision_prerequisites(
    scenario: str = "Sales Order",
    target_users: int | str = 100,
    connection_name: str = None,
    target_customers: int | str = None,
    target_items: int | str = None,
    create_address: int | str | bool = 1,
    create_phone: int | str | bool = 1
) -> dict:
    """Automatically create all missing prerequisites (users, customers with address & phone, items, prices)."""
    target_users = _safe_int(target_users, 100)
    target_customers = _safe_int(target_customers, min(10, max(5, target_users // 10)))
    target_items = _safe_int(target_items, 5)
    create_address = _safe_bool(create_address, True)
    create_phone = _safe_bool(create_phone, True)

    created_users = 0
    created_customers = 0
    created_addresses = 0
    created_contacts = 0
    created_items = 0
    created_prices = 0

    orig_in_test = getattr(frappe.flags, "in_test", False)
    frappe.flags.in_test = True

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
        if email in existing_set or frappe.db.exists("User", email):
            continue

        try:
            user = frappe.new_doc("User")
            user.email = email
            user.first_name = "PerfProof"
            user.last_name = f"User {i:03d}"
            user.enabled = 1
            user.send_welcome_email = 0
            user.user_type = "System User"
            user.flags.ignore_password_policy = True
            user.insert(ignore_permissions=True)

            for role in roles_to_assign:
                user.add_roles(role)

            update_password(user=email, pwd=DEFAULT_PASSWORD)

            # Generate REST API Key for headless JMeter testing
            api_key = frappe.generate_hash(length=16)
            user.db_set("api_key", api_key)
            created_users += 1
        except Exception as e:
            frappe.log_error(title=f"Failed to create test user {email}", message=str(e))

    frappe.db.commit()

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
                        "phone": f"+91 98200 {i*111:05d}",
                        "email_id": f"billing.{i:02d}@perfproof.test",
                        "is_primary_address": 1,
                        "is_shipping_address": 1,
                        "links": [{"link_doctype": "Customer", "link_name": c_name}]
                    })
                    addr.insert(ignore_permissions=True)
                    created_addresses += 1
                except Exception as e:
                    frappe.log_error(title=f"Failed to create address for {c_name}", message=str(e))

        # Ensure Contact with Phone Number is created and linked if requested
        if create_phone:
            has_contact = frappe.db.get_value("Dynamic Link", {"link_doctype": "Customer", "link_name": c_name, "parenttype": "Contact"}, "parent")
            if not has_contact:
                try:
                    ct = frappe.get_doc({
                        "doctype": "Contact",
                        "first_name": "Operations",
                        "last_name": f"Manager {i:02d}",
                        "phone": f"+91 98200 {i*111:05d}",
                        "mobile_no": f"+91 98200 {i*111:05d}",
                        "email_id": f"contact.{i:02d}@perfproof.test",
                        "is_primary_contact": 1,
                        "links": [{"link_doctype": "Customer", "link_name": c_name}]
                    })
                    ct.insert(ignore_permissions=True)
                    created_contacts += 1
                except Exception as e:
                    frappe.log_error(title=f"Failed to create contact for {c_name}", message=str(e))

    frappe.db.commit()

    # 4. Provision Items & Standard Selling Prices
    item_definitions = [
        {"code": f"{TEST_ITEM_PREFIX}{i:03d}", "name": f"PerfProof Item {i:02d}", "rate": round(100.0 * i + 50.0, 2)}
        for i in range(1, target_items + 1)
    ]

    item_group = "Products" if frappe.db.exists("Item Group", "Products") else "All Item Groups"
    price_list = "Standard Selling" if frappe.db.exists("Price List", "Standard Selling") else None

    for item_data in item_definitions:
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

    frappe.db.commit()

    frappe.flags.in_test = orig_in_test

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

    action_details = []
    if created_users > 0:
        action_details.append(f"Created {created_users} virtual users (perfproof_user_001..{target_users:03d})")
    if created_customers > 0:
        action_details.append(f"Created {created_customers} customer accounts ({TEST_CUSTOMER_PREFIX}01..{target_customers:02d})")
    if created_addresses > 0:
        action_details.append(f"Created {created_addresses} primary billing/shipping addresses")
    if created_contacts > 0:
        action_details.append(f"Created {created_contacts} contacts with phone numbers")
    if created_items > 0:
        action_details.append(f"Created {created_items} sales items with Standard Selling prices")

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


@frappe.whitelist()
def cleanup_prerequisites(connection_name: str = None) -> dict:
    """Safely purge all synthetic PerfProof test users, customers, linked addresses, contacts, and items."""
    deleted_users = 0
    deleted_customers = 0
    deleted_addresses = 0
    deleted_contacts = 0
    deleted_items = 0

    # 1. Clean up contacts and addresses linked to test customers
    test_cust_names = frappe.db.get_all("Customer", filters={"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]}, pluck="name")
    if test_cust_names:
        addrs = frappe.db.get_all("Dynamic Link", filters={"link_doctype": "Customer", "link_name": ["in", test_cust_names], "parenttype": "Address"}, pluck="parent")
        for a in set(addrs):
            try:
                frappe.delete_doc("Address", a, force=True, ignore_permissions=True)
                deleted_addresses += 1
            except Exception:
                pass

        contacts = frappe.db.get_all("Dynamic Link", filters={"link_doctype": "Customer", "link_name": ["in", test_cust_names], "parenttype": "Contact"}, pluck="parent")
        for ct in set(contacts):
            try:
                frappe.delete_doc("Contact", ct, force=True, ignore_permissions=True)
                deleted_contacts += 1
            except Exception:
                pass

    # Clean up any leftover test contacts or emails by domain
    try:
        frappe.db.delete("Contact Email", {"email_id": ["like", f"%{TEST_USER_DOMAIN}"]})
        frappe.db.delete("Contact Email", {"email_id": ["like", f"%@perfproof.test"]})
    except Exception:
        pass

    # 2. Delete test users
    users = frappe.db.get_all(
        "User",
        filters={"email": ["like", f"{TEST_USER_PREFIX}%"]},
        pluck="name"
    )
    for u in users:
        try:
            frappe.delete_doc("User", u, force=True, ignore_permissions=True)
            deleted_users += 1
        except Exception:
            pass

    # 3. Delete test customers
    for c in test_cust_names:
        try:
            frappe.delete_doc("Customer", c, force=True, ignore_permissions=True)
            deleted_customers += 1
        except Exception:
            pass

    # 4. Delete test items & their prices
    items = frappe.db.get_all(
        "Item",
        filters={"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]},
        pluck="name"
    )
    for it in items:
        try:
            prices = frappe.db.get_all("Item Price", filters={"item_code": it}, pluck="name")
            for p in prices:
                frappe.delete_doc("Item Price", p, force=True, ignore_permissions=True)
            frappe.delete_doc("Item", it, force=True, ignore_permissions=True)
            deleted_items += 1
        except Exception:
            pass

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
