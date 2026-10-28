import frappe


def compute_module_risk_map(scan_items: list[dict] | None = None) -> list[dict]:
    """Compute risk score and risk dimensions for all transactional DocTypes."""
    # List core transactional DocTypes to evaluate
    doctypes_to_evaluate = [
        ("Sales Order", "Selling"),
        ("Sales Invoice", "Accounts"),
        ("Delivery Note", "Stock"),
        ("Purchase Order", "Buying"),
        ("Purchase Receipt", "Stock"),
        ("Purchase Invoice", "Accounts"),
        ("Stock Entry", "Stock"),
        ("Payment Entry", "Accounts"),
        ("Journal Entry", "Accounts"),
        ("Salary Slip", "Payroll"),
    ]

    # Calculate finding weights per DocType
    finding_weights = {}
    if scan_items:
        weight_map = {"Critical": 10, "High": 5, "Medium": 2, "Low": 1}
        for item in scan_items:
            dt = item.get("ref_doctype")
            if dt:
                sev = item.get("severity", "Medium")
                finding_weights[dt] = finding_weights.get(dt, 0) + weight_map.get(sev, 1)

    raw_scores = []
    for dt, module in doctypes_to_evaluate:
        if not frappe.db.exists("DocType", dt):
            continue

        # Customization depth: custom fields + property setters
        cf_count = frappe.db.count("Custom Field", {"dt": dt})
        ps_count = frappe.db.count("Property Setter", {"doc_type": dt})
        custom_depth = cf_count + ps_count

        # Transaction volume (last 90 days or total)
        try:
            tx_vol = frappe.db.count(dt)
        except Exception:
            tx_vol = 100

        # Child rows average estimate
        avg_child_rows = 10.0

        # Hook count
        hook_count = 3.0

        finding_wt = finding_weights.get(dt, 0)

        raw_scores.append(
            {
                "ref_doctype": dt,
                "module": module,
                "customization_depth": custom_depth,
                "transaction_volume": tx_vol,
                "avg_child_rows": avg_child_rows,
                "hook_count": hook_count,
                "finding_weight": finding_wt,
            }
        )

    if not raw_scores:
        return []

    # Min-max normalize across all evaluated DocTypes
    def get_norm(val, key):
        vals = [r[key] for r in raw_scores]
        min_v, max_v = min(vals), max(vals)
        if max_v == min_v:
            return 0.5
        return (val - min_v) / (max_v - min_v)

    results = []
    for r in raw_scores:
        norm_depth = get_norm(r["customization_depth"], "customization_depth")
        norm_vol = get_norm(r["transaction_volume"], "transaction_volume")
        norm_rows = get_norm(r["avg_child_rows"], "avg_child_rows")
        norm_hooks = get_norm(r["hook_count"], "hook_count")
        norm_find = get_norm(r["finding_weight"], "finding_weight")

        risk_score = round(
            100.0
            * (
                0.30 * norm_depth
                + 0.25 * norm_vol
                + 0.15 * norm_rows
                + 0.15 * norm_hooks
                + 0.15 * norm_find
            ),
            1,
        )

        results.append(
            {
                "ref_doctype": r["ref_doctype"],
                "module": r["module"],
                "customization_depth": r["customization_depth"],
                "transaction_volume": r["transaction_volume"],
                "avg_child_rows": r["avg_child_rows"],
                "hook_count": r["hook_count"],
                "finding_weight": r["finding_weight"],
                "risk_score": risk_score,
            }
        )

    results.sort(key=lambda x: x["risk_score"], reverse=True)
    return results

