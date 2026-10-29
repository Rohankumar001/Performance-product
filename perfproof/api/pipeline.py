import frappe
from perfproof.pipeline.orchestrator import PerformancePipeline, ensure_prerequisites
from perfproof.load_splitter.bench_runner import LoadSplitterBenchmark
from perfproof.load_splitter.api import get_splitter_stats


@frappe.whitelist(allow_guest=True)
def save_target_config(target_url: str, username: str = "Administrator", password: str = ""):
    """Persist the active staging target configuration across Pipeline, Splitter, and DeployTrace."""
    clean_url = str(target_url or "http://pp.localhost:8004").strip().rstrip("/")
    import re
    clean_url = re.sub(r"/(app|desk)(/.*)?$", "", clean_url)

    frappe.db.set_default("perfproof_target_url", clean_url)
    frappe.db.set_default("perfproof_target_username", username)
    if password:
        frappe.db.set_default("perfproof_target_password", password)
    frappe.db.commit()

    import json
    cfg = {
        "target_url": clean_url,
        "username": username,
        "has_password": bool(password or frappe.db.get_default("perfproof_target_password")),
        "saved_on": frappe.utils.now(),
    }
    frappe.cache().set_value("perfproof_target_staging_config", json.dumps(cfg))
    return cfg


@frappe.whitelist(allow_guest=True)
def get_target_config():
    """Retrieve the saved active staging target configuration."""
    target_url = frappe.db.get_default("perfproof_target_url") or "http://pp.localhost:8004"
    username = frappe.db.get_default("perfproof_target_username") or "Administrator"
    has_pwd = bool(frappe.db.get_default("perfproof_target_password"))
    return {
        "target_url": target_url,
        "username": username,
        "has_password": has_pwd,
    }


@frappe.whitelist(allow_guest=True)
def get_latest_pipeline_run():
    """Retrieve the latest cached pipeline run report so it stays back after navigation."""
    import json
    raw = frappe.cache().get_value("perfproof_latest_pipeline_telemetry")
    if raw:
        try:
            return json.loads(raw)
        except Exception:
            pass
    return None


@frappe.whitelist(allow_guest=True)
def run_full_pipeline(
    target_url: str = "http://pp.localhost:8004",
    username: str = "Administrator",
    password: str = "admin",
    scenario: str = "Simulate 100 concurrent users creating Sales Orders",
    concurrency: int = 100,
    duration: int = 5,
):
    """Execute the 4-stage autonomous performance engineering pipeline via API."""
    # Persist the active target URL for DeployTrace and other views
    save_target_config(target_url=target_url, username=username, password=password)

    pipeline = PerformancePipeline(target_url=target_url)
    results = pipeline.run_all(
        username=username,
        password=password,
        scenario_description=scenario,
        concurrency=int(concurrency),
        duration_sec=int(duration),
    )
    return results


@frappe.whitelist(allow_guest=True)
def run_load_splitter(total_requests: int = 30, concurrency: int = 10):
    """Execute the Dynamic Time-Windowed Load Splitter benchmark via API."""
    import json
    bench = LoadSplitterBenchmark("http://pp.localhost:8004")
    res = bench.run_benchmark(total_requests=int(total_requests), concurrency=int(concurrency))
    try:
        frappe.cache().set_value("perfproof_latest_splitter_telemetry", json.dumps(res))
    except Exception:
        pass
    return res


@frappe.whitelist(allow_guest=True)
def get_load_splitter_telemetry():
    """Retrieve live Redis slot and drain statistics."""
    return get_splitter_stats()


@frappe.whitelist(allow_guest=True)
def seed_bulk_orders(count: int = 5000):
    """Execute high-speed multi-row bulk database seeding via API."""
    import time
    from perfproof.safety.guard import assert_stage_site
    assert_stage_site()

    target_count = int(count or 5000)
    prereqs = ensure_prerequisites(target_concurrency=20)
    company = prereqs.get("company", "Pre production Setup")
    users = prereqs.get("users", ["Administrator"])

    now_ts = frappe.utils.now()
    today_val = frappe.utils.today()
    time_val = "14:30:00"
    batch_size = 2000

    start_num = frappe.db.sql("SELECT count(*) FROM `tabSales Order`")[0][0]
    t0 = time.time()

    for b in range(0, target_count, batch_size):
        p_rows = []
        i_rows = []
        chunk = min(batch_size, target_count - b)
        for i in range(1, chunk + 1):
            idx = start_num + b + i
            docname = f"SAL-ORD-BULK-{idx:06d}"
            owner = users[idx % len(users)]
            p_rows.append((
                docname, now_ts, now_ts, owner, owner, 0, 0,
                company, "SAL-ORD-.YYYY.-", "Test Customer", "Test Customer",
                "Sales", today_val, today_val, time_val, "Draft", 300.0, 300.0, "INR"
            ))
            i_rows.append((
                frappe.generate_hash(length=10), now_ts, now_ts, owner, owner, 0, 1,
                "TEST-ITEM-01", "Test Item 01", 2.0, "Nos", 150.0, 300.0, 300.0,
                docname, "items", "Sales Order"
            ))
        frappe.db.bulk_insert(
            "Sales Order",
            fields=["name", "creation", "modified", "modified_by", "owner", "docstatus", "idx",
                    "company", "naming_series", "customer", "customer_name",
                    "order_type", "transaction_date", "delivery_date", "transaction_time",
                    "status", "net_total", "grand_total", "currency"],
            values=p_rows
        )
        frappe.db.bulk_insert(
            "Sales Order Item",
            fields=["name", "creation", "modified", "modified_by", "owner", "docstatus", "idx",
                    "item_code", "item_name", "qty", "stock_uom", "rate", "amount", "base_amount",
                    "parent", "parentfield", "parenttype"],
            values=i_rows
        )
        frappe.db.commit()

    dt = time.time() - t0
    total_now = frappe.db.sql("SELECT count(*) FROM `tabSales Order`")[0][0]

    out = {
        "status": "SUCCESS",
        "seeded_count": target_count,
        "elapsed_seconds": round(dt, 2),
        "orders_per_sec": round(target_count / max(dt, 0.01), 1),
        "total_in_database": total_now,
        "users_count": len(users),
    }
    try:
        import json
        frappe.cache().set_value("perfproof_latest_seeder_telemetry", json.dumps(out))
    except Exception:
        pass
    return out


@frappe.whitelist(allow_guest=True)
def get_order_stats():
    """Get database total and user distribution."""
    total = frappe.db.sql("SELECT count(*) FROM `tabSales Order`")[0][0]
    users_count = frappe.db.sql("SELECT count(DISTINCT owner) FROM `tabSales Order`")[0][0]
    recent = frappe.db.sql("SELECT name, owner, grand_total, creation FROM `tabSales Order` ORDER BY creation DESC LIMIT 5", as_dict=True)
    return {
        "total_sales_orders": total,
        "distinct_owners": users_count,
        "recent_orders": recent,
    }
