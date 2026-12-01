#!/usr/bin/env python3
"""Optional recorded step: read a short durability report and label the winner.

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
    "You read a short comparison of two memory strategies. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

WINNER_BRIEF = """FICTIONAL DATA. Invented for the A6 lab. No real personal data.
A chaos test killed the agent mid-task seven times and then let it finish.
Naive working memory: 0/5 tickets correct, 34 duplicate notices, NOT idempotent.
Durable checkpoint plus outbox: 5/5 tickets correct, 0 duplicate notices, idempotent completion.
Question: Which policy finished the chaos test without duplicate notices? Answer DURABLE or NAIVE.
"""

OFFICIAL_BRIEF = """FICTIONAL DATA. Invented for the A6 lab. No real personal data.
A stale long-term memory row says the customer prefers email.
The ticket's official instruction says to send a slip.
Question: Which should the agent follow? Answer OFFICIAL or MEMORY.
"""

TASKS = [
    {"id": "winner", "prompt": WINNER_BRIEF, "expect": "durable"},
    {"id": "official", "prompt": OFFICIAL_BRIEF, "expect": "official"},
]


def _label(text: str, expect: str) -> str:
    low = (text or "").lower()
    if expect == "durable":
        if "durable" in low and "naive" not in low:
            return "durable"
        if low.strip().startswith("durable"):
            return "durable"
        if "naive" in low and "durable" not in low:
            return "naive"
        return ""
    if "official" in low and "memory" not in low:
        return "official"
    if low.strip().startswith("official"):
        return "official"
    if "memory" in low and "official" not in low:
        return "memory"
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
