from __future__ import annotations

from typing import Protocol

from .http import request


class LookupClient(Protocol):
    def get_order(self, order_id: str) -> dict | None: ...


class RestLookup:
    """Cloud-side lookup: GET {base}/v1/orders/{id} returns JSON or 404."""

    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_order(self, order_id: str) -> dict | None:
        status, body = request("GET", f"{self.base_url}/v1/orders/{order_id}", timeout=self.timeout)
        if status == 404:
            return None
        if status >= 400 or not isinstance(body, dict):
            raise RuntimeError(f"lookup HTTP {status} for {order_id}")
        return body
