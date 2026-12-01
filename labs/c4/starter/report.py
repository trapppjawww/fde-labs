"""Starter report: a JSON blob, missing the reliability table."""

from __future__ import annotations

import json
from pathlib import Path


def render(summary: dict, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"pass1": summary.get("pass1"), "ok": summary.get("ok")}, indent=2), encoding="utf-8")
