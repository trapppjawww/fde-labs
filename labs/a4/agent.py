#!/usr/bin/env python3
"""Optional recorded step: read a short context-budget report and label the winner.

  python agent.py --target solution
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \\
      python agent.py --target solution
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_TOKENS = 40
SYSTEM = (
    "You read a short comparison of two context strategies. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

BUDGET_BRIEF = """FICTIONAL DATA. Invented for the A4 lab. No real personal data.
Naive history: 2/6 checkpoints, 7965 lab tokens, OVER a 9000-token budget, stopped early.
Compaction plus notes: 6/6 checkpoints, 7195 lab tokens, under budget.
Question: Which strategy stayed under budget and finished the task? Answer BUDGETED or NAIVE.
"""

ERROR_BRIEF = """FICTIONAL DATA. Invented for the A4 lab. No real personal data.
A budgeted policy copies errors into its notes (for example, READ ERROR: unknown document) and keeps going.
A naive policy drops nothing but also never writes notes, then runs out of budget.
Question: Should compaction keep errors in the notes so the agent can recover? Answer KEEP ERRORS or DROP ERRORS.
"""

TASKS = [
    {"id": "winner", "prompt": BUDGET_BRIEF, "expect": "budgeted"},
    {"id": "errors", "prompt": ERROR_BRIEF, "expect": "keep errors"},
]


def _label(text: str, expect: str) -> str:
    low = (text or "").lower()
    if expect == "budgeted":
        if "budgeted" in low and "naive" not in low:
            return "budgeted"
        if low.strip().startswith("budgeted"):
            return "budgeted"
        if "naive" in low and "budgeted" not in low:
            return "naive"
        return ""
    if "keep errors" in low:
        return "keep errors"
    if "drop errors" in low:
        return "drop errors"
    return ""


def run_task(task: dict, *, settings=None, fixture_set: str | None = None) -> dict:
    c = complete(
        [{"role": "user", "content": task["prompt"]}],
        system=SYSTEM,
        max_tokens=MAX_TOKENS,
        temperature=0.0,
        settings=settings,
        lab_dir=LAB,
        fixture_set=fixture_set or DEFAULT_FIXTURE_SET,
    )
    text = c.text or ""
    word = _label(text, task["expect"])
    return {"id": task["id"], "final": text, "ok": word == task["expect"], "expect": task["expect"], "word": word}


def run_all(*, target: str = "solution", settings=None, fixture_set: str | None = None) -> list[dict]:
    _ = target
    return [run_task(t, settings=settings, fixture_set=fixture_set) for t in TASKS]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="solution")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    if a.target:
        os.environ["LAB_TARGET"] = a.target
    rows = run_all(target=a.target, settings=load_settings())
    for r in rows:
        mark = "ok" if r["ok"] else "FAIL"
        print(f"  [{mark}] {r['id']}: {r['word'] or r['final']!r} (expect {r['expect']})")
        if a.show:
            print(r["final"])
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
