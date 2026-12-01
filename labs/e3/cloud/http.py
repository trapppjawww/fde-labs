"""Tiny stdlib HTTP helper used by the frozen cloud clients."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any


def request(method: str, url: str, *, json_body: dict | None = None, timeout: float = 5.0) -> tuple[int, Any]:
    data = None
    headers = {"Accept": "application/json, application/xml, text/xml, text/plain"}
    if json_body is not None:
        data = json.dumps(json_body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            status = getattr(resp, "status", 200)
    except urllib.error.HTTPError as exc:
        raw = exc.read() or b""
        return exc.code, _decode(raw)
    text = raw.decode("utf-8", errors="replace")
    if not text:
        return status, None
    if text[:1] in "{[":
        try:
            return status, json.loads(text)
        except json.JSONDecodeError:
            return status, text
    return status, text


def _decode(raw: bytes) -> Any:
    text = raw.decode("utf-8", errors="replace")
    if text[:1] in "{[":
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text
    return text
