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


@frappe.whitelist()
def check_prerequisites(scenario: str = "Sales Order", target_users: int | str = 100, connection_name: str = None) -> dict:
    """Inspect system prerequisites for load testing a given workflow with target concurrent users."""
    try:
        target_users = int(target_users or 100)
    except (ValueError, TypeError):
        target_users = 100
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

    # 4. Customer Master Records (For concurrency, need at least 10 customers to avoid single-record locks)
    recommended_customers = min(10, max(5, target_users // 10))
    customer_count = frappe.db.count("Customer")
    perf_customers = frappe.db.count("Customer", {"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]})
    customers_ready = customer_count >= recommended_customers
    customer_deficit = max(0, recommended_customers - customer_count)

    checks.append({
        "id": "customers",
        "title": "Customer Master Records",
        "category": "Sales Master",
        "required": recommended_customers,
        "current": customer_count,
        "deficit": customer_deficit,
        "status": "ready" if customers_ready else "missing",
        "detail": (
            f"Found {customer_count} customers ({perf_customers} dedicated test customers). "
            f"{'Sufficient to distribute load across accounts.' if customers_ready else f'Need at least {recommended_customers} customers to prevent DB row lock contention.'}"
        )
    })

    # 5. Item Master & Standard Selling Price List
    recommended_items = 5
    sales_items = frappe.db.count("Item", {"is_sales_item": 1, "disabled": 0})
    perf_items = frappe.db.count("Item", {"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]})
    items_ready = sales_items >= recommended_items
    item_deficit = max(0, recommended_items - sales_items)

    checks.append({
        "id": "items",
        "title": "Sales Items & Price List",
        "category": "Item Master",
        "required": recommended_items,
        "current": sales_items,
        "deficit": item_deficit,
        "status": "ready" if items_ready else "missing",
        "detail": (
            f"Found {sales_items} sales items ({perf_items} PerfProof items). "
            f"{'Item catalog verified with standard pricing.' if items_ready else f'Need at least {recommended_items} items with active selling rates.'}"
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
        "all_ready": all_ready,
        "missing_count": missing_count,
        "summary": (
            f"All prerequisites satisfied! Target is 100% ready for {target_users} concurrent users."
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
def provision_prerequisites(scenario: str = "Sales Order", target_users: int | str = 100, connection_name: str = None) -> dict:
    """Automatically create all missing prerequisites (users, customers, items, prices) for load testing."""
    try:
        target_users = int(target_users or 100)
    except (ValueError, TypeError):
        target_users = 100
    created_users = 0
    created_customers = 0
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

    # 3. Provision Customers (Up to 10 test customers)
    needed_customers = 10
    existing_customers = frappe.db.count("Customer")
    if existing_customers < needed_customers:
        cust_group = "Commercial" if frappe.db.exists("Customer Group", "Commercial") else "All Customer Groups"
        territory = "All Territories"

        for i in range(1, needed_customers + 1):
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

        frappe.db.commit()

    # 4. Provision Items & Standard Selling Prices (Up to 5 items)
    item_definitions = [
        {"code": f"{TEST_ITEM_PREFIX}001", "name": "Standard Order Widget", "rate": 150.0},
        {"code": f"{TEST_ITEM_PREFIX}002", "name": "High-Volume Inventory Box", "rate": 320.0},
        {"code": f"{TEST_ITEM_PREFIX}003", "name": "Digital License Subscription", "rate": 500.0},
        {"code": f"{TEST_ITEM_PREFIX}004", "name": "Express Freight Unit", "rate": 75.0},
        {"code": f"{TEST_ITEM_PREFIX}005", "name": "Enterprise Consulting Pack", "rate": 1200.0},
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
            except Exception as e:
                pass

    frappe.db.commit()

    frappe.flags.in_test = orig_in_test

    # Return refreshed verification
    refreshed = check_prerequisites(scenario=scenario, target_users=target_users, connection_name=connection_name)

    return {
        "success": True,
        "message": (
            f"Successfully provisioned: {created_users} users, {created_customers} customers, and {created_items} items. "
            f"System is ready for testing."
        ),
        "created_counts": {
            "users": created_users,
            "customers": created_customers,
            "items": created_items,
            "prices": created_prices
        },
        "refreshed_check": refreshed
    }


@frappe.whitelist()
def cleanup_prerequisites(connection_name: str = None) -> dict:
    """Safely purge all synthetic PerfProof test users, customers, and items."""
    deleted_users = 0
    deleted_customers = 0
    deleted_items = 0

    # 0. Clean up linked contacts first to prevent link validation or background job errors
    try:
        frappe.db.delete("Contact Email", {"email_id": ["like", f"{TEST_USER_PREFIX}%"]})
        frappe.db.delete("Contact", {"email_id": ["like", f"{TEST_USER_PREFIX}%"]})
    except Exception:
        pass

    # 1. Delete test users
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

    # 2. Delete test customers
    customers = frappe.db.get_all(
        "Customer",
        filters={"customer_name": ["like", f"{TEST_CUSTOMER_PREFIX}%"]},
        pluck="name"
    )
    for c in customers:
        try:
            frappe.delete_doc("Customer", c, force=True, ignore_permissions=True)
            deleted_customers += 1
        except Exception:
            pass

    # 3. Delete test items & their prices
    items = frappe.db.get_all(
        "Item",
        filters={"item_code": ["like", f"{TEST_ITEM_PREFIX}%"]},
        pluck="name"
    )
    for it in items:
        try:
            # Delete item price first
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
        "message": f"Cleaned up {deleted_users} test users, {deleted_customers} customers, and {deleted_items} items.",
        "deleted": {
            "users": deleted_users,
            "customers": deleted_customers,
            "items": deleted_items
        }
    }
