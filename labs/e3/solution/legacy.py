"""Parse a legacy XML export using the field map in the plant profile — not a per-site fork."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime

from cloud.http import request


def _text(el: ET.Element | None) -> str:
    if el is None or el.text is None:
        return ""
    return el.text.strip()


def _pick(item: ET.Element, spec: dict) -> str:
    if "attr" in spec:
        return (item.attrib.get(spec["attr"]) or "").strip()
    path = spec.get("path")
    if not path:
        return ""
    return _text(item.find(path))


def _date(value: str, kind: str | None) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if kind == "yyyymmdd" and len(value) == 8 and value.isdigit():
        return datetime.strptime(value, "%Y%m%d").date().isoformat()
    if len(value) >= 10 and value[4] == "-" and value[7] == "-":
        return value[:10]
    return value


def parse_export(xml_text: str, erp: dict) -> dict[str, dict]:
    root = ET.fromstring(xml_text)
    item_tag = erp["item"]
    fields: dict = erp["fields"]
    status_map = {str(k).lower(): v for k, v in (erp.get("status_map") or {}).items()}
    found: dict[str, dict] = {}
    for item in root.iter():
        if item.tag != item_tag and item.tag.split("}", 1)[-1] != item_tag:
            continue
        raw = {name: _pick(item, spec) for name, spec in fields.items()}
        oid = raw.get("order_id") or ""
        if not oid:
            continue
        status_raw = raw.get("status") or ""
        status = status_map.get(status_raw.lower(), status_map.get(status_raw, status_raw))
        eta_spec = fields.get("eta") or {}
        found[oid] = {
            "order_id": oid,
            "customer": raw.get("customer") or "",
            "email": raw.get("email") or "",
            "status": status,
            "eta": _date(raw.get("eta") or "", eta_spec.get("date")),
        }
    return found


class XmlLookup:
    """Legacy lookup: download the plant's full XML export and index it with the profile map."""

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
