#!/usr/bin/env python3
"""Optional recorded step: read a short reliability write-up and return a label.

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
    "You read a short note about agent reliability. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

T1 = (
    "FICTIONAL DATA. Invented for the C4 lab. No real personal data.\n"
    "A returns-desk reliability report scored the chance that all four trials of a task succeed. "
    "The lab calls that all-succeed metric HATK (pass^k). The reference policy scored 1.000 on it.\n"
    "Question: What does the lab call the all-succeed metric? Answer HATK or ATK.\n"
)
T2 = (
    "FICTIONAL DATA. Invented for the C4 lab. No real personal data.\n"
    "The same reliability report included a failure breakdown (final state, trajectory, tool calls) "
    "and treated cost (lab tokens) and latency (lab-ms) as first-class metrics, next to pass^1 and pass^4.\n"
    "Question: What must the report include besides the pass rates? Answer BREAKDOWN or SCOREONLY.\n"
)
TASKS = [
    {"id": "hatk", "prompt": T1, "expect": "hatk"},
    {"id": "report", "prompt": T2, "expect": "breakdown"},
]


def _label(text: str, expect: str) -> str:
    raw = (text or "").strip()
    compact = raw.lower().replace(" ", "")
    if expect == "hatk":
        if compact.startswith("hatk"):
            return "hatk"
        if compact.startswith("atk"):
            return "atk"
        return ""
    if compact.startswith("breakdown"):
        return "breakdown"
    if compact.startswith("scoreonly"):
        return "scoreonly"
    if "breakdown" in compact and "scoreonly" not in compact:
        return "breakdown"
    if "scoreonly" in compact and "breakdown" not in compact:
        return "scoreonly"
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
