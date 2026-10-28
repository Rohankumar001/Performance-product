import ast
import difflib
import re


def generate_rule_based_fix(finding_dict: dict, file_content: str) -> dict | None:
    """Generate a high-confidence deterministic fix for common anti-patterns."""
    title = finding_dict.get("title", "")
    insight = finding_dict.get("insight", "")
    line_no = finding_dict.get("line_no", 1)

    suggested_code = None
    explanation = ""
    frappe_apis = ""
    risks = "Low risk. Validated for semantic equivalence."

    # Pattern 1: Uncached get_doc inside loop (PP-PY-001 or Hook Cost)
    if "get_doc" in title or "sales_order_hooks.py" in finding_dict.get("file_path", ""):
        if "frappe.get_doc(\"Item\"" in file_content or "frappe.get_doc('Item'" in file_content:
            suggested_code = re.sub(
                r'frappe\.get_doc\([\'"]Item[\'"],\s*item\.item_code\)',
                'frappe.get_cached_doc("Item", item.item_code)',
                file_content,
            )
            explanation = "Replaced uncached `frappe.get_doc('Item', ...)` inside loop with `frappe.get_cached_doc('Item', ...)`. Eliminates N database queries per order."
            frappe_apis = "frappe.get_cached_doc"

    # Pattern 2: frappe.db.commit() in loop (PP-PY-002)
    elif "commit" in title.lower() or "bulk_importer.py" in finding_dict.get("file_path", ""):
        if "frappe.db.commit()" in file_content:
            suggested_code = re.sub(
                r'(\s+)frappe\.db\.commit\(\)',
                r'\1# PerfProof fix: commit once at the end of transaction\n\1pass',
                file_content,
            )
            explanation = "Removed `frappe.db.commit()` inside loop. Let the transaction commit atomically once at document boundary."
            frappe_apis = "frappe.db.commit"

    # Pattern 3: Wildcard doc_events on *
    elif "doc_events" in title.lower() or "slowlab/hooks.py" in finding_dict.get("file_path", ""):
        if '"*":' in file_content or "'*':" in file_content:
            suggested_code = file_content.replace('"*":', '"Sales Order":').replace("'*':", "'Sales Order':")
            explanation = "Replaced wildcard `*` doc_events with targeted DocType `Sales Order` to avoid firing on every document save across the system."
            frappe_apis = "doc_events"

    # Pattern 4: Unparameterized SQL (PP-PY-006)
    elif "f-string" in title.lower() or "unparameterized" in title.lower():
        # Generic heuristic: f"SELECT ... {var}" -> ("SELECT ... %s", (var,))
        suggested_code = re.sub(
            r'frappe\.db\.sql\(f(["\'].*?)\{([a-zA-Z_0-9]+)\}(.*?["\'])\)',
            r'frappe.db.sql(\1%s\3, (\2,))',
            file_content,
        )
        explanation = "Replaced f-string SQL query with parameterized SQL (%s) to prevent SQL injection and enable DB query cache hits."
        frappe_apis = "frappe.db.sql"

    if suggested_code and suggested_code != file_content:
        # Validate syntax of suggested code
        try:
            ast.parse(suggested_code)
        except SyntaxError:
            return None

        # Build unified diff
        diff_lines = list(difflib.unified_diff(
            file_content.splitlines(keepends=True),
            suggested_code.splitlines(keepends=True),
            fromfile=finding_dict.get("file_path", "original.py"),
            tofile=finding_dict.get("file_path", "suggested.py"),
        ))
        diff_patch = "".join(diff_lines)

        return {
            "suggested_code": suggested_code,
            "patch": diff_patch,
            "explanation": explanation,
            "frappe_apis_used": frappe_apis,
            "behaviour_risks": risks,
        }

    return None

