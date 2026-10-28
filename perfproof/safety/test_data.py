import frappe

SKIP_DOCTYPES = {
    "PerfProof Created Doc",
    "PerfProof Run",
    "PerfProof Step Stat",
    "PerfProof Query Stat",
    "PerfProof Hook Stat",
    "PerfProof Lock Event",
    "PerfProof Job Stat",
    "PerfProof Finding",
    "Version",
    "Activity Log",
    "Access Log",
    "Comment",
    "Error Log",
    "Communication",
    "Deleted Document",
}


def track_created_doc(doc, method=None):
    """Track documents created during a traced load test."""
    trace = getattr(frappe.local, "perfproof", None)
    if trace is None:
        return

    if doc.doctype in SKIP_DOCTYPES or getattr(doc.meta, "istable", False):
        return

    if hasattr(trace, "created_docs"):
        trace.created_docs.append((doc.doctype, doc.name))


def purge_run_docs(run_id: str) -> int:
    """Cancel and delete documents created during a run in reverse dependency order."""
    if not run_id:
        return 0

    docs = frappe.get_all(
        "PerfProof Created Doc",
        filters={"run": run_id},
        fields=["name", "ref_doctype", "ref_name", "docstatus_at_end"],
        order_by="seq desc",
    )

    deleted_count = 0
    for row in docs:
        dt = row.ref_doctype
        dn = row.ref_name
        try:
            if not frappe.db.exists(dt, dn):
                continue

            doc = frappe.get_doc(dt, dn)
            if doc.docstatus == 1:
                doc.cancel()
            frappe.delete_doc(dt, dn, force=True, ignore_permissions=True)
            deleted_count += 1
        except Exception as e:
            frappe.log_error(title=f"Failed to cleanup test doc {dt} {dn}", message=str(e))

    frappe.db.delete("PerfProof Created Doc", {"run": run_id})
    frappe.db.commit()
    return deleted_count

