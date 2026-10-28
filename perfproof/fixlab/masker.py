import ast
import re

SECRET_PATTERNS = [
    re.compile(r'(?i)(api[_-]?key|secret|token|password|auth|private[_-]?key)\s*=\s*["\'][^"\']+["\']'),
    re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),  # email
    re.compile(r'\b\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}\b'),  # GSTIN
]

ALLOWED_FRAMEWORK_STRINGS = {
    "Sales Order", "Purchase Order", "Item", "Customer", "Supplier", "Company",
    "DocType", "User", "Role", "GL Entry", "Stock Ledger Entry", "validate",
    "on_submit", "on_cancel", "before_insert", "after_insert", "on_update",
}


def mask_code(code_str: str) -> tuple[str, dict]:
    """Mask sensitive string literals and secrets before code is sent to an external AI model.
    Returns (masked_code, token_map) where token_map is strictly kept on the server."""
    token_map = {}
    counter = 0

    masked_code = code_str

    # 1. Mask secrets and PII
    for pat in SECRET_PATTERNS:
        matches = pat.findall(masked_code)
        for m in matches:
            if isinstance(m, tuple):
                m = m[0]
            if len(m) > 4:
                token = f"<secret_{counter}>"
                token_map[token] = m
                masked_code = masked_code.replace(m, token)
                counter += 1

    # 2. Mask non-framework string literals using AST if valid python
    try:
        tree = ast.parse(masked_code)
        strings_to_mask = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                val = node.value
                if val not in ALLOWED_FRAMEWORK_STRINGS and len(val) > 1:
                    strings_to_mask.append(val)

        for s in strings_to_mask:
            token = f"<str_{counter}>"
            token_map[token] = s
            # Replace single or double quoted occurrences
            masked_code = re.sub(rf'([\'"]){re.escape(s)}([\'"])', rf'\1{token}\2', masked_code)
            counter += 1
    except SyntaxError:
        pass

    return masked_code, token_map


def unmask_code(masked_code: str, token_map: dict) -> str:
    """Reconstruct original code by restoring masked strings and secrets."""
    unmasked = masked_code
    for token, original in token_map.items():
        unmasked = unmasked.replace(token, original)
    return unmasked

