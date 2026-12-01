"""Grade starter/root_cause.md: a named span, a magnitude, and a next step. Conservative on purpose."""

from __future__ import annotations

import re
from pathlib import Path

SPAN = re.compile(r"execute_tool\s+\w+|invoke_agent\s+\w+|\bchat\b", re.I)
MAGNITUDE = re.compile(r"\d+(?:\.\d+)?\s*[×x]|p95|\d+\s*ms|\d+\s*%", re.I)
NEXT = re.compile(r"check|deploy|index|retry|provider|database|api|timeout|lock|next", re.I)


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing {path.name}"]
    text = path.read_text(encoding="utf-8")
    if "TODO" in text:
        return ["root_cause.md still has TODO placeholders"]
    out = []
    if not SPAN.search(text):
        out.append("name the span that got slower (e.g. execute_tool lookup_order)")
    if not MAGNITUDE.search(text):
        out.append("state the magnitude (p95, a ratio like 150×, or milliseconds)")
    if not NEXT.search(text):
        out.append("say what you would check next")
    return out
