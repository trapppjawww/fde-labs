"""Grade the data-quality report a stakeholder would read."""

from __future__ import annotations

from pathlib import Path

REQUIRED = (
    "fictional data",
    "no real personal",
    "schema",
    "contract",
    "emial",
    ".example",
    "555",
    "customers",
    "orders",
    "invoices",
)


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return ["missing report"]
    text = path.read_text(encoding="utf-8", errors="replace").lower()
    missing = [n for n in REQUIRED if n.lower() not in text]
    out = []
    if missing:
        out.append("missing: " + ", ".join(missing))
    if "<table" not in text:
        out.append("needs an HTML table of discovered columns")
    if "typo" not in text and "correction" not in text:
        out.append("should mention a typo or a notes-sheet correction")
    if "cancel" not in text:
        out.append("should mention an email cancellation")
    return out
