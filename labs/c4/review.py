from __future__ import annotations
from pathlib import Path

REQUIRED = (
    "fictional data", "no real personal", "pass^1", "pass^4", "pass@4",
    "failure", "trajectory", "tool", "cost", "latency", "simulated",
    "lab tokens", "lab-ms",
)


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return ["missing report"]
    text = path.read_text(encoding="utf-8", errors="replace").lower()
    # pass^1 in HTML may be pass^1 already; normalize
    missing = [n for n in REQUIRED if n.lower() not in text]
    out = []
    if missing:
        out.append("missing: " + ", ".join(missing))
    if "<table" not in text:
        out.append("needs an HTML table of pass^1, pass@4, pass^4 and the failure breakdown")
    return out
