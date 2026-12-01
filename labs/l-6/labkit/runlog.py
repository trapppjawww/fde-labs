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


def measured(lab_dir: Path, path: str = "runs/runs.jsonl") -> list[dict]:
    """Average measured tokens per call, grouped by provider, model and reasoning effort.

    Base cost estimates on these numbers, not on guesses: output_tokens already include
    hidden reasoning tokens, which can be several times the visible answer.
    """
    p = Path(lab_dir) / path
    rows = []
    if p.is_file():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    groups: dict = {}
    for r in rows:
        if not r.get("ok", True) or r.get("mode") == "recorded" or "input_tokens" not in r:
            continue
        k = (r.get("provider", "?"), r.get("model", "?"), r.get("reasoning_effort") or "-")
        g = groups.setdefault(k, {"calls": 0, "input": 0, "output": 0, "reasoning": 0, "reasoning_seen": 0, "usd": 0.0})
        g["calls"] += 1
        g["input"] += int(r.get("input_tokens") or 0)
        g["output"] += int(r.get("output_tokens") or 0)
        if r.get("reasoning_tokens") is not None:
            g["reasoning"] += int(r["reasoning_tokens"])
            g["reasoning_seen"] += 1
        g["usd"] += float(r.get("cost_usd") or 0.0)
    out = []
    for (prov, model, effort), g in sorted(groups.items()):
        n = g["calls"]
        out.append({
            "provider": prov, "model": model, "effort": effort, "calls": n,
            "avg_input_tokens": round(g["input"] / n, 1),
            "avg_output_tokens": round(g["output"] / n, 1),
            "avg_reasoning_tokens": round(g["reasoning"] / g["reasoning_seen"], 1) if g["reasoning_seen"] else None,
            "avg_usd_per_call": round(g["usd"] / n, 8),
        })
    return out
