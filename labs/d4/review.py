"""Grade the before-and-after report a stakeholder would read."""

from __future__ import annotations

from pathlib import Path


REQUIRED = (
    "pass rate",
    "n=",
    "before",
    "after",
    "pricing.json",
    "2026-12-01",
    "gpt-6-luna",
    "gpt-6.1-terra",
    "measured on this box",
    "50%",
    "$0",
)


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return ["missing report"]
    raw = path.read_text(encoding="utf-8", errors="replace")
    text = raw.lower()
    missing = [needle for needle in REQUIRED if needle.lower() not in text]
    out = []
    if missing:
        out.append("missing: " + ", ".join(missing))
    if "<table" not in text and "<table>" not in text:
        out.append("needs an HTML table a stakeholder can scan")
    if "ship" not in text and "do not ship" not in text:
        out.append("needs a SHIP or DO NOT SHIP decision")
    if "hosted-api" not in text.replace(" ", "").replace("_", "-") and "hosted api" not in text:
        # accept either phrasing of the latency caveat
        if "not a hosted" not in text and "not hosted" not in text:
            out.append("latency must say it is not a hosted-API number")
    return out
