"""Write the before-and-after report. The starter dumps raw JSON."""

from __future__ import annotations

import json
from pathlib import Path


def render(summary: dict, dest: Path) -> Path:
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return dest
