"""Parse and check tool_review.md (used by the tests and check.py)."""

from __future__ import annotations

import re
from pathlib import Path

import bad_tools

BAD_NAMES = [t["name"] for t in bad_tools.TOOLS]
THRESHOLD_PCT = 50.0  # holdout success your tools must reach...
MARGIN_PTS = 30.0     # ...and beat the bad set by, on the same model in the same run


def parse(path: Path) -> dict[str, tuple[str, str]]:
    rows = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] in BAD_NAMES:
            rows[cells[0]] = (cells[1], cells[2])
    return rows


def problems(path: Path, tool_names: list[str]) -> list[str]:
    rows = parse(path)
    out = [f"missing row for {n}" for n in BAD_NAMES if n not in rows]
    for name, (fate, why) in rows.items():
        m = re.fullmatch(r"(merged into|renamed to)\s+`?([a-z_]+)`?|dropped", fate.strip())
        if not m:
            out.append(f"{name}: fate must be 'merged into <tool>', 'renamed to <tool>' or 'dropped' (got '{fate}')")
        elif m.group(2) and m.group(2) not in tool_names:
            out.append(f"{name}: '{m.group(2)}' is not one of your tools ({', '.join(tool_names)})")
        if len(why.split()) < 8 or why.upper().startswith("TODO"):
            out.append(f"{name}: 'why' needs at least 8 words")
    return out
