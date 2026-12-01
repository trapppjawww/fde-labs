from __future__ import annotations
from pathlib import Path

REQUIRED = (
    "fictional data", "no real personal", "hook", "skill", "conventions",
    "headless", "ci", "pr", "tests", "secret", "scope", "maintainer",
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
        out.append("needs an HTML table of the PR rubric and hidden CI")
    return out
