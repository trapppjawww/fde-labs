"""Starter parser: hard-coded to the first plant's tags. That is the octopus — it will not travel."""

from __future__ import annotations

import xml.etree.ElementTree as ET

from cloud.http import request


def parse_export(xml_text: str, erp: dict | None = None) -> dict[str, dict]:
    # TODO: use erp["item"], erp["fields"] and erp["status_map"] from the profile.
    # This starter only understands Oakmere's <Order id=...> / <Due> ISO layout.
    root = ET.fromstring(xml_text)
    found: dict[str, dict] = {}
    for item in root.iter("Order"):
        oid = (item.attrib.get("id") or "").strip()
        if not oid:
            continue
        raw_status = (item.findtext("Status") or "").strip()
        found[oid] = {
            "order_id": oid,
            "customer": (item.findtext("Customer") or "").strip(),
            "email": (item.findtext("Email") or "").strip(),
            "status": {
                "In Shop": "in_shop",
                "Ready for Ship": "ready_for_ship",
                "Shipped": "shipped",
                "On Hold": "on_hold",
                "Cancelled": "cancelled",
            }.get(raw_status, raw_status),
            "eta": (item.findtext("Due") or "").strip(),
        }
    return found


class XmlLookup:
    def __init__(self, base_url: str, erp: dict, timeout: float = 5.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.erp = erp
        self.timeout = timeout
        self._index: dict[str, dict] | None = None

    def _load(self) -> dict[str, dict]:
        if self._index is None:
            status, body = request("GET", self.base_url + "/export", timeout=self.timeout)
            if status >= 400 or not isinstance(body, str):
                raise RuntimeError(f"legacy export HTTP {status}")
            self._index = parse_export(body, self.erp)
        return self._index

    def get_order(self, order_id: str) -> dict | None:
        return self._load().get(order_id)
