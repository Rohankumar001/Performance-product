import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import frappe
from frappe import _


class TargetClient:
    """HTTP REST client to interact with target Frappe/ERPNext sites across v13-v16."""

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        api_secret: str | None = None,
        verify_ssl: bool = True,
        timeout: int = 15,
    ):
        self.base_url = (base_url or "").rstrip("/")
        self.api_key = api_key or ""
        self.api_secret = api_secret or ""
        self.verify_ssl = bool(verify_ssl)
        self.timeout = timeout

        self.session = requests.Session()
        retries = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[502, 503, 504],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retries)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

        self._logged_in_cookies = False

    def _get_headers(self) -> dict:
        headers = {
            "Accept": "application/json",
            "User-Agent": "PerfProof-Runner/1.0",
        }
        # If API key and secret provided, use Token auth
        if self.api_key and self.api_secret:
            # Check if api_key looks like an API key (length > 10) or Administrator username
            if ":" not in self.api_key and len(self.api_key) > 8:
                headers["Authorization"] = f"token {self.api_key}:{self.api_secret}"
        return headers

    def authenticate_if_needed(self):
        """If using username/password login rather than API token."""
        if self._logged_in_cookies:
            return True

        if self.api_key and self.api_secret and len(self.api_key) <= 8 or self.api_key == "Administrator":
            # Treat as desk username / password
            url = f"{self.base_url}/api/method/login"
            try:
                res = self.session.post(
                    url,
                    data={"usr": self.api_key, "pwd": self.api_secret},
                    verify=self.verify_ssl,
                    timeout=self.timeout,
                )
                if res.status_code == 200:
                    self._logged_in_cookies = True
                    return True
            except Exception:
                pass
        return False

    def get(self, endpoint: str, params: dict | None = None) -> requests.Response:
        url = endpoint if endpoint.startswith(("http://", "https://")) else f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = self._get_headers()
        return self.session.get(url, params=params, headers=headers, verify=self.verify_ssl, timeout=self.timeout)

    def post(self, endpoint: str, data: dict | None = None, json_data: dict | None = None) -> requests.Response:
        url = endpoint if endpoint.startswith(("http://", "https://")) else f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = self._get_headers()
        return self.session.post(
            url, data=data, json=json_data, headers=headers, verify=self.verify_ssl, timeout=self.timeout
        )

