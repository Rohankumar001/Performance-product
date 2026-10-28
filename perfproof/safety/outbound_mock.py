import json
from urllib.parse import urlparse
import requests
import frappe

_ORIGINAL = requests.sessions.Session.request
ALLOW_HOSTS = {"localhost", "127.0.0.1"}

MOCKS = {
    "gst.gov.in": (200, {"success": True, "message": "PerfProof mock response", "result": {}}),
    "einvoice": (200, {"success": True, "message": "PerfProof mock e-invoice response"}),
    "ewaybill": (200, {"success": True, "message": "PerfProof mock e-way bill response"}),
    "razorpay.com": (200, {"id": "pp_mock_pay", "status": "created"}),
    "stripe.com": (200, {"id": "pp_mock_stripe", "status": "succeeded"}),
}


def _patched(self, method, url, *args, **kwargs):
    trace = getattr(frappe.local, "perfproof", None)
    if trace is None:
        return _ORIGINAL(self, method, url, *args, **kwargs)

    host = (urlparse(url).hostname or "").lower()
    if host in ALLOW_HOSTS or host.endswith(".local"):
        return _ORIGINAL(self, method, url, *args, **kwargs)

    if hasattr(trace, "record_blocked_call"):
        trace.record_blocked_call(method, host)

    for fragment, (status, body) in MOCKS.items():
        if fragment in host:
            return _fake_response(status, body, url)

    return _fake_response(503, {"message": "Blocked by PerfProof safety layer during active test run"}, url)


def _fake_response(status: int, body: dict, url: str) -> requests.models.Response:
    resp = requests.models.Response()
    resp.status_code = status
    resp._content = json.dumps(body).encode("utf-8")
    resp.headers["Content-Type"] = "application/json"
    resp.url = url
    return resp


def install_once():
    """Install outbound mock patch on requests Session."""
    if requests.sessions.Session.request is not _patched:
        requests.sessions.Session.request = _patched

