"""Grade the short loop write-up a colleague would read."""

from __future__ import annotations

from pathlib import Path

REQUIRED = (
    "fictional data",
    "no real personal",
    "append",
    "tool result",
    "max turns",
    "budget",
    "stream",
    "stop",
    "loop",
    "lab tokens",
    "read",
    "write",
    "edit",
    "bash",
)


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return ["missing report"]
    text = path.read_text(encoding="utf-8", errors="replace").lower()
    missing = [n for n in REQUIRED if n.lower() not in text]
    out: list[str] = []
    if missing:
        out.append("missing: " + ", ".join(missing))
    if "<table" not in text:
        out.append("needs an HTML table of the ten scripted tasks")
    return out
