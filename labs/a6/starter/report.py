"""Starter write-up: a JSON dump. The exam expects a stakeholder HTML comparison."""

from __future__ import annotations

import json
from pathlib import Path


def render(summary: dict, dest: Path) -> None:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
