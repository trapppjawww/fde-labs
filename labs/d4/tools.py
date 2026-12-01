"""Catalog tools. Each call waits TOOL_DELAY_MS to stand in for I/O.

Wall times that include this wait are measured on this box. They are a fair
serial-vs-parallel comparison on this machine, not a hosted-API latency.
"""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from accounting import LAB, load_catalog

# Simulated tool I/O. Short enough that the bench stays under a few seconds,
# long enough that cache hits and parallel calls show up in the wall time.
TOOL_DELAY_MS = 80
LATENCY_NOTE = "measured on this box (tool waits are simulated; no hosted API was called)"


class Tools:
    def __init__(self, catalog: dict | None = None, delay_ms: int = TOOL_DELAY_MS):
        self.catalog = catalog or load_catalog()
        self.delay_ms = delay_ms
        self.calls: list[dict] = []

    def _wait(self) -> None:
        if self.delay_ms:
            time.sleep(self.delay_ms / 1000)

    def lookup_order(self, order_id: str) -> dict:
        self._wait()
        oid = (order_id or "").strip().upper()
        row = self.catalog["orders"].get(oid)
        rec = {"tool": "lookup_order", "ok": row is not None, "order_id": oid}
        self.calls.append(rec)
        if row is None:
            return {"error": f"unknown order {oid}"}
        return dict(row)

    def lookup_policy(self, topic: str) -> dict:
        self._wait()
        key = (topic or "").strip().lower()
        policies = self.catalog["policies"]
        if key not in policies:
            # light aliasing so models can pass "return" / "returns"
            if "return" in key or "refund" in key:
                key = "returns"
            elif "ship" in key:
                key = "shipping"
            elif "warr" in key or "defect" in key:
                key = "warranty"
        rec = {"tool": "lookup_policy", "ok": key in policies, "topic": key}
        self.calls.append(rec)
        if key not in policies:
            return {"error": f"unknown policy {topic}"}
        return {"topic": key, "text": policies[key]}

    def lookup_faq(self, query: str) -> dict:
        self._wait()
        q = (query or "").strip().lower()
        faqs = self.catalog["faqs"]
        # Prefer an exact id, otherwise a keyword.
        if q in faqs:
            key = q
        else:
            key = _faq_key(q)
        rec = {"tool": "lookup_faq", "ok": key in faqs, "id": key}
        self.calls.append(rec)
        if key not in faqs:
            return {"error": "no FAQ match"}
        return {"id": key, "text": faqs[key]}

    def run(self, calls: list[tuple[str, str]], *, parallel: bool) -> list[dict]:
        """Run (tool_name, argument) pairs. Independent calls may run in parallel."""
        if not calls:
            return []
        if not parallel or len(calls) == 1:
            return [self._dispatch(name, arg) for name, arg in calls]
        out: list[dict | None] = [None] * len(calls)
        with ThreadPoolExecutor(max_workers=len(calls)) as pool:
            fut = {pool.submit(self._dispatch, name, arg): i for i, (name, arg) in enumerate(calls)}
            for f in as_completed(fut):
                out[fut[f]] = f.result()
        return [x or {"error": "missing"} for x in out]

    def _dispatch(self, name: str, arg: str) -> dict:
        if name == "lookup_order":
            return self.lookup_order(arg)
        if name == "lookup_policy":
            return self.lookup_policy(arg)
        if name == "lookup_faq":
            return self.lookup_faq(arg)
        return {"error": f"unknown tool {name}"}


def _faq_key(q: str) -> str:
    if "hour" in q or "open" in q:
        return "hours"
    if "track" in q:
        return "track"
    if "invoice" in q or "bill" in q:
        return "invoice"
    if "account" in q:
        return "account"
    if "international" in q or "outside the us" in q or "other countries" in q:
        return "international"
    return ""


def order_id_in(text: str) -> str | None:
    m = re.search(r"\bORD-\d+\b", text or "", re.I)
    return m.group(0).upper() if m else None


def dump_calls(path: Path, calls: list[dict]) -> None:
    path.write_text(json.dumps(calls, indent=2), encoding="utf-8")
