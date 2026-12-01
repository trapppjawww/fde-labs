#!/usr/bin/env python3
"""Build the reference 200-case golden set from traces_pool.jsonl (deterministic, no model).

  python data/make_golden.py
"""

from __future__ import annotations

import json
import random
import sys
from collections import defaultdict
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from corpus import read_jsonl, write_jsonl  # noqa: E402

WANT = {
    ("prod_sample", "ok"): 80,
    ("synthetic", "ok"): 4,
    ("prod_sample", "hallucinated_fact"): 16,
    ("prod_sample", "wrong_or_missing_tool"): 16,
    ("prod_sample", "policy_error"): 16,
    ("prod_sample", "pii_leak"): 16,
    ("prod_sample", "ignored_tool_error"): 16,
    ("prod_sample", "wrong_write"): 14,
    ("prod_sample", "handoff_failure"): 14,
    ("synthetic", "policy_error"): 6,
    ("synthetic", "pii_leak"): 2,
}

META = {
    "format": "c2-dataset/1",
    "name": "returns-agent-golden-v1",
    "version": "1",
    "created_at": "2026-11-30",
    "description": (
        "200-case golden set for a planted-bug returns/support agent. Sampled from the "
        "420-trace pool so every failure type appears, organic failures are the majority "
        "of the fail class, a handful of synthetic cases are labeled by dimension, and "
        "dev/test do not share ids."
    ),
    "corpus": "corpus-v1",
    "cases": "cases.jsonl",
}


def case_row(t: dict, label: dict, split: str) -> dict:
    row = {
        "id": t["id"],
        "split": split,
        "source": t["source"],
        "version": t["version"],
        "collected_at": t["collected_at"],
        "provenance": (
            "organic prod_sample from traces_pool.jsonl (planted-bug corpus corpus-v1)"
            if t["source"] == "prod_sample"
            else "synthetic, dimension=" + (t.get("synthetic_dimension") or "unspecified") + " (corpus-v1)"
        ),
        "primary": label["primary"],
    }
    if t.get("synthetic_dimension"):
        row["synthetic_dimension"] = t["synthetic_dimension"]
    return row


def build(seed: int = 42) -> list[dict]:
    traces = read_jsonl(LAB / "data" / "traces_pool.jsonl")
    labels = {r["id"]: r for r in read_jsonl(LAB / "data" / "expert_labels_pool.jsonl")}
    by: dict[tuple, list] = defaultdict(list)
    for t in traces:
        by[(t["source"], labels[t["id"]]["primary"])].append(t)
    rng = random.Random(seed)
    picked = []
    for key, n in WANT.items():
        pool = list(by[key])
        rng.shuffle(pool)
        if len(pool) < n:
            raise SystemExit(f"not enough pool rows for {key}: {len(pool)} < {n}")
        picked.extend(pool[:n])
    grouped: dict[tuple, list] = defaultdict(list)
    for t in picked:
        grouped[(t["source"], labels[t["id"]]["primary"])].append(t)
    dev, test = [], []
    for rows in grouped.values():
        rows = list(rows)
        rng.shuffle(rows)
        n_test = max(0, min(len(rows) - (1 if len(rows) > 1 else 0), round(len(rows) * 0.4)))
        test.extend(rows[:n_test])
        dev.extend(rows[n_test:])
    cases = [case_row(t, labels[t["id"]], "dev") for t in dev] + [case_row(t, labels[t["id"]], "test") for t in test]
    cases.sort(key=lambda c: (c["split"], c["id"]))
    return cases


def main() -> None:
    cases = build()
    out = LAB / "solution"
    out.mkdir(exist_ok=True)
    (out / "dataset.json").write_text(json.dumps(META, indent=2) + "\n")
    write_jsonl(out / "cases.jsonl", cases)
    print(f"wrote {len(cases)} cases to {out / 'cases.jsonl'}")


if __name__ == "__main__":
    main()
