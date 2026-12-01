"""Starter report: a JSON dump, not a colleague-ready write-up."""

from __future__ import annotations

import json
from pathlib import Path


def render(summary: dict, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
