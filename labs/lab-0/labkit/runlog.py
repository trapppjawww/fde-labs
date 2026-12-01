"""Append-only JSONL run log (runs/runs.jsonl, gitignored).

Logs model, tokens, cost and latency. Never logs keys, headers or prompts'
secrets; prompts are stored only as a short hash.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
from pathlib import Path


def log_run(lab_dir: Path, record: dict) -> Path:
    runs = Path(lab_dir) / "runs"
    runs.mkdir(exist_ok=True)
    path = runs / "runs.jsonl"
    entry = {"ts": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
    entry.update(record)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return path


def read_runs(lab_dir: Path) -> list[dict]:
    path = Path(lab_dir) / "runs" / "runs.jsonl"
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def short_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
