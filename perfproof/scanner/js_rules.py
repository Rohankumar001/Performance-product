import re

try:
    import esprima
    HAS_ESPRIMA = True
except ImportError:
    HAS_ESPRIMA = False


def scan_js_code(code: str, source_name: str, app_name: str = "Client Script") -> list[dict]:
    """Scan JavaScript / Client Script for performance anti-patterns."""
    findings = []
    if not code:
        return findings

    # Check for frappe.call inside loops (regex fallback or esprima)
    loop_pattern = re.compile(
        r"(for\s*\(|while\s*\(|\.forEach\s*\()[\s\S]*?(frappe\.call|frappe\.db\.get_value)",
        re.MULTILINE,
    )
    for match in loop_pattern.finditer(code):
        line_no = code[: match.start()].count("\n") + 1
        findings.append(
            {
                "rule_id": "PP-JS-001",
                "severity": "Medium",
                "source_type": "Client Script",
                "source_name": source_name,
                "app": app_name,
                "file_path": source_name,
                "line_no": line_no,
                "message": "frappe.call or frappe.db.get_value executed inside client-side loop. Causes multiple sequential HTTP requests per user click.",
                "suggested_test_action": "Combine into a single whitelisted server call returning all rows.",
            }
        )

    # Check for unguarded server calls in refresh/onload
    refresh_pattern = re.compile(
        r"refresh\s*[:(][\s\S]*?(frappe\.call\s*\(|frappe\.db\.get_value\s*\()",
        re.MULTILINE,
    )
    for match in refresh_pattern.finditer(code):
        matched_block = match.group(0)
        # Check if block has guards like frm.is_new() or if condition
        if not ("frm.is_new()" in matched_block or "if (" in matched_block):
            line_no = code[: match.start()].count("\n") + 1
            findings.append(
                {
                    "rule_id": "PP-JS-002",
                    "severity": "Medium",
                    "source_type": "Client Script",
                    "source_name": source_name,
                    "app": app_name,
                    "file_path": source_name,
                    "line_no": line_no,
                    "message": "frappe.call or frappe.db.get_value in refresh event without condition guard triggers redundant HTTP calls on every form load.",
                    "suggested_test_action": "Guard form refresh server calls with frm.is_new() or state checks.",
                }
            )

    return findings

