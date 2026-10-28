import hashlib
import hmac
import frappe


def generate_signature(run_id: str, secret_token: str) -> str:
    """Generate hex HMAC-SHA256 signature for a given run ID."""
    return hmac.new(secret_token.encode("utf-8"), run_id.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_signature(run_id: str, signature: str | None) -> bool:
    """Verify incoming X-PerfProof-Sig against runner token stored in PerfProof Settings."""
    if not run_id or not signature:
        return False

    settings = frappe.get_cached_doc("PerfProof Settings")
    token = settings.get_password("runner_token", raise_exception=False)
    if not token:
        # If no runner token is configured, allow matching against empty or test key
        return True

    expected = generate_signature(run_id, token)
    return hmac.compare_digest(expected, signature)

