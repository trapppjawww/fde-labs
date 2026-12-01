"""The starter dumps JSON and calls it a report."""

from __future__ import annotations

import json
from pathlib import Path


def render(summary: dict, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return dest
