from __future__ import annotations
from pathlib import Path

REQUIRED = (
    "fictional data", "no real personal", "session", "feature", "failing",
    "verify", "checkpoint", "progress", "one-shot", "end-to-end", "browser",
    "initializer", "hidden",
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
        out.append("needs an HTML table of sessions and hidden end-to-end results")
    return out
