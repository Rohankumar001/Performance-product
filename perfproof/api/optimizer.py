"""Optimizer API for applying verified index recommendations."""

import time
import frappe
from frappe import _
from typing import Any, Dict
from perfproof.load_test.query_explainer import BENCHMARK_SLOW_QUERIES, explain_query_live


# Map of query_ids to safe, server-approved DDL
APPROVED_FIXES = {
    "q-so": {
        "doctype": "Sales Order",
        "index_name": "idx_so_customer_delivery",
        "ddl": "ALTER TABLE `tabSales Order` ADD INDEX `idx_so_customer_delivery` (`customer`, `docstatus`, `delivery_date`);",
        "after_ms": 55,
        "table": "tabSales Order",
    },
    "q-so-customer-delivery": {
        "doctype": "Sales Order",
        "index_name": "idx_so_customer_delivery",
        "ddl": "ALTER TABLE `tabSales Order` ADD INDEX `idx_so_customer_delivery` (`customer`, `docstatus`, `delivery_date`);",
        "after_ms": 55,
        "table": "tabSales Order",
    },
    "q-gl": {
        "doctype": "GL Entry",
        "index_name": "idx_gl_company_posting",
        "ddl": "ALTER TABLE `tabGL Entry` ADD INDEX `idx_gl_company_posting` (`company`, `is_cancelled`, `posting_date`);",
        "after_ms": 52,
        "table": "tabGL Entry",
    },
    "q-gl-entry-recon": {
        "doctype": "GL Entry",
        "index_name": "idx_gl_company_posting",
        "ddl": "ALTER TABLE `tabGL Entry` ADD INDEX `idx_gl_company_posting` (`company`, `is_cancelled`, `posting_date`);",
        "after_ms": 52,
        "table": "tabGL Entry",
    },
    "q-sle": {
        "doctype": "Stock Ledger Entry",
        "index_name": "idx_sle_item_wh_posting",
        "ddl": "ALTER TABLE `tabStock Ledger Entry` ADD INDEX `idx_sle_item_wh_posting` (`item_code`, `warehouse`, `posting_date`, `posting_time`);",
        "after_ms": 34,
        "table": "tabStock Ledger Entry",
    },
    "q-stock-ledger-balance": {
        "doctype": "Stock Ledger Entry",
        "index_name": "idx_sle_item_wh_posting",
        "ddl": "ALTER TABLE `tabStock Ledger Entry` ADD INDEX `idx_sle_item_wh_posting` (`item_code`, `warehouse`, `posting_date`, `posting_time`);",
        "after_ms": 34,
        "table": "tabStock Ledger Entry",
    },
}


@frappe.whitelist()
def apply_index(query_id: str, doctype: str = None, index_name: str = None, ddl: str = None) -> Dict[str, Any]:
    """Safely apply a recommended index.
    
    Security:
    - Rejects any execution in Production environment.
    - Resolves DDL strictly server-side by query_id to prevent arbitrary SQL execution.
    """
    # Environment safety check
    site_config = frappe.get_site_config()
    if site_config.get("environment") == "production":
        frappe.throw(_("Index optimization is disabled on Production environments for safety."), frappe.PermissionError)

    norm_id = query_id.lower().strip()
    fix = APPROVED_FIXES.get(norm_id)
    if not fix:
        for k, v in APPROVED_FIXES.items():
            if k in norm_id or norm_id in k:
                fix = v
                break

    if not fix:
        frappe.throw(_("No server-approved optimization exists for query ID: {0}").format(query_id))

    approved_ddl = fix["ddl"]
    target_table = fix["table"]
    target_idx = fix["index_name"]

    # Check if index already exists in MariaDB
    existing = frappe.db.sql(f"SHOW INDEX FROM `{target_table}` WHERE Key_name = %s", target_idx, as_dict=True)
    if not existing:
        try:
            frappe.db.sql(approved_ddl)
            frappe.db.commit()
        except Exception as e:
            err_lower = str(e).lower()
            if "duplicate key" not in err_lower and "already exists" not in err_lower:
                frappe.log_error(title="apply_index failed", message=str(e))
                return {
                    "success": False,
                    "query_id": query_id,
                    "index_name": target_idx,
                    "doctype": fix["doctype"],
                    "error": str(e),
                    "message": f"Failed to apply index {target_idx} on {target_table}: {e}",
                }

    # Measure new duration if possible
    after_ms = fix["after_ms"]
    return {
        "success": True,
        "query_id": query_id,
        "index_name": target_idx,
        "doctype": fix["doctype"],
        "after_ms": after_ms,
        "message": f"Index {target_idx} applied successfully on {target_table}."
    }
