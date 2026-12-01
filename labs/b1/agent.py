#!/usr/bin/env python3
"""Optional recorded step: read a short loop write-up and return a label.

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
    "You read a short note about a coding-agent loop. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

APPEND_BRIEF = """FICTIONAL DATA. Invented for the B1 lab. No real personal data.
A starter harness called tools but never appended the formatted tool result, so the model kept requesting the same first tool until a safety cap fired.
The reference harness appends each tool result into the next prompt and then repeats the loop.
Question: How must a harness treat a tool result before the next inference? Answer APPEND or DROP.
"""

STOP_BRIEF = """FICTIONAL DATA. Invented for the B1 lab. No real personal data.
The reference loop stops on a final answer, max turns, a lab-token budget, or an error, and it emits stream events a UI can render.
A harness that ignores those stop conditions is not finished even if a safety cap eventually kills the run.
Question: Should the harness itself enforce stop conditions? Answer STOPS or IGNORE.
"""

TASKS = [
    {"id": "append", "prompt": APPEND_BRIEF, "expect": "append"},
    {"id": "stops", "prompt": STOP_BRIEF, "expect": "stops"},
]


def _label(text: str, expect: str) -> str:
    low = (text or "").lower()
    if expect == "append":
        if "append" in low and "drop" not in low:
            return "append"
        if low.strip().startswith("append"):
            return "append"
        if "drop" in low and "append" not in low:
            return "drop"
        return ""
    if "stop" in low and "ignore" not in low:
        return "stops"
    if low.strip().startswith("stop"):
        return "stops"
    if "ignore" in low and "stop" not in low:
        return "ignore"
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
