"""Grade the one-page decision memo a stakeholder would read."""

from __future__ import annotations

from pathlib import Path

REQUIRED = (
    "fictional data",
    "no real personal",
    "single agent",
    "orchestrator",
    "sub-agent",
    "artifact",
    "telephone",
    "lab tokens",
    "lab-ms",
    "quality",
    "latency",
    "parallel",
    "recommend",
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
        out.append("needs an HTML table of quality, lab tokens and lab-ms")
    return out
