"""Load JSONL traces and labels, and compute agreement."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict]) -> None:
    Path(path).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def by_id(rows: list[dict], key: str = "id") -> dict[str, dict]:
    return {r[key]: r for r in rows}


def cohen_kappa(gold: list[str], pred: list[str]) -> float:
    """Cohen's kappa for two label lists of the same length (same item order)."""
    if not gold or len(gold) != len(pred):
        return 0.0
    n = len(gold)
    labels = sorted(set(gold) | set(pred))
    po = sum(a == b for a, b in zip(gold, pred)) / n
    cg, cp = Counter(gold), Counter(pred)
    pe = sum((cg[l] / n) * (cp[l] / n) for l in labels)
    if pe >= 1:
        return 1.0 if po >= 1 else 0.0
    return (po - pe) / (1 - pe)


def accuracy(gold: list[str], pred: list[str]) -> float:
    if not gold:
        return 0.0
    return sum(a == b for a, b in zip(gold, pred)) / len(gold)
