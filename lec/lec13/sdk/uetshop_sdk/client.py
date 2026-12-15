import time
from urllib.parse import quote

import requests


class APIError(Exception):
    def __init__(self, code: str, message: str, status: int):
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message


class UetShopClient:
    def __init__(self, api_key: str, base: str = "http://localhost:5000",
                 retries: int = 3, timeout: float = 10):
        if not api_key.startswith(("sk_test_", "sk_live_")) or not api_key[8:].strip():
            raise ValueError("API key phải bắt đầu bằng sk_test_ hoặc sk_live_ và có giá trị.")
        if retries < 0 or timeout <= 0:
            raise ValueError("retries >= 0 và timeout > 0")
        self.session = requests.Session()
        self.session.headers["X-API-Key"] = api_key
        self.base = base.rstrip("/") + "/api/v1"
        self.retries = retries
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs) -> dict:
        for attempt in range(self.retries + 1):
            response = self.session.request(
                method, self.base + path, timeout=self.timeout, allow_redirects=False, **kwargs
            )
            status = response.status_code
            if 200 <= status < 300:
                return response.json()
            if (status == 429 or 500 <= status < 600) and attempt < self.retries:
                delay = 2 ** attempt
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    delay = max(delay, int(retry_after))
                time.sleep(delay)
                continue
            try:
                error = response.json()["error"]
                raise APIError(error["code"], error["message"], status)
            except (ValueError, KeyError, TypeError):
                raise APIError("http_error", response.text, status) from None

    def pricing(self) -> dict:
        return self._request("GET", "/pricing")

    def usage(self, cid: str, tier: str = "free") -> dict:
        return self._request("GET", "/usage/" + quote(cid, safe=""), params={"tier": tier})

    def create_return(self, order_id: str, sku: str, reason: str) -> dict:
        return self._request("POST", "/returns", json={
            "order_id": order_id, "sku": sku, "reason": reason
        })

    def list_returns(self, page: int = 1) -> dict:
        return self._request("GET", "/returns", params={"page": page})

    def get_return(self, return_id: int) -> dict:
        return self._request("GET", f"/returns/{return_id}")

    def decide_return(self, return_id: int, status: str) -> dict:
        return self._request("PATCH", f"/returns/{return_id}", json={"status": status})

    def metrics(self) -> dict:
        return self._request("GET", "/admin/metrics")
