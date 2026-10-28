import hashlib
import re
import sqlparse


def fingerprint(query: str) -> tuple[str, str]:
    """Normalize SQL query by stripping comments, whitespace, and replacing literal values with '?'.

    Returns (fingerprint_hash, normalized_sql).
    """
    if not query:
        return ("", "")

    # Format and strip comments
    formatted = sqlparse.format(query, strip_comments=True, reindent=False)

    # Normalize whitespace
    normalized = re.sub(r"\s+", " ", formatted).strip()

    # Replace string literals
    normalized = re.sub(r"'(?:\\.|[^'\\])*'", "?", normalized)

    # Replace numeric literals (standalone digits not part of identifiers)
    normalized = re.sub(r"\b\d+\b", "?", normalized)

    # Hash normalized fingerprint
    fp_hash = hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]

    return (fp_hash, normalized)

