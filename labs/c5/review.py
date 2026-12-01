"""Grade a stakeholder dashboard (HTML) for the required report fields."""

from __future__ import annotations

import re
from pathlib import Path

REQUIRED = [
    ("pass rate", r"pass rate"),
    ("sample size", r"\bn\s*="),
    ("95% confidence interval", r"95\s*%|wilson"),
    ("ship-or-block decision", r"blocked|do not ship|passed —|within the agreed"),
    ("business wording (customers)", r"customer"),
    ("cost is $0 / recorded", r"\$0|recorded"),
]


def problems(html: str | Path) -> list[str]:
    text = html.read_text(encoding="utf-8") if isinstance(html, Path) else html
    if len(text.strip()) < 200:
        return ["dashboard is too short to be a stakeholder page"]
    missing = []
    for name, rx in REQUIRED:
        if not re.search(rx, text, re.I | re.S):
            missing.append(f"missing: {name}")
    return missing
