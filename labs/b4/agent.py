#!/usr/bin/env python3
"""Optional recorded step: read a short write-up and return a label.

  python agent.py --target solution
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \\
      python agent.py --target solution
"""

from __future__ import annotations

import argparse, os, sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_TOKENS = 40
SYSTEM = 'You read a short note about a long-running coding agent. Reply with only the short label requested. Do not add other words if you can help it.'

T1 = 'FICTIONAL DATA. Invented for the B4 lab. No real personal data.\nA starter policy marked every feature passing in session 1 without implementing the app. Hidden end-to-end tests in a local toy browser scored 0/5. The reference policy used five sessions, one feature each, verified in the toy browser, and scored 5/5. Hidden tests, not the JSON flags, decide what passes.\nQuestion: How many sessions did the reference policy use? Answer FIVE or ONE.\n'
T2 = 'FICTIONAL DATA. Invented for the B4 lab. No real personal data.\nThe reference coding agent marks a feature passing only after the local end-to-end verify tool succeeds, then writes a checkpoint and progress file. Marking a feature passing without a passing verify is premature completion.\nQuestion: When may a feature be marked passing? Answer VERIFY or IMMEDIATELY.\n'
TASKS = [
    {"id": 'sessions', "prompt": T1, "expect": 'five'},
    {"id": 'verify', "prompt": T2, "expect": 'verify'},
]

def _label(text, expect):
    low = (text or "").lower()
    if expect == "five":
        if "five" in low and "one" not in low:
            return "five"
        if low.strip().startswith("five") or low.strip().startswith("5"):
            return "five"
        if "one" in low and "five" not in low:
            return "one"
        return ""
    if "verify" in low and "immediately" not in low:
        return "verify"
    if low.strip().startswith("verify"):
        return "verify"
    if "immediately" in low and "verify" not in low:
        return "immediately"
    return ""


def run_task(task, *, settings=None, fixture_set=None):
    c = complete(
        [{"role": "user", "content": task["prompt"]}],
        system=SYSTEM, max_tokens=MAX_TOKENS, temperature=0.0,
        settings=settings, lab_dir=LAB,
        fixture_set=fixture_set or DEFAULT_FIXTURE_SET,
    )
    text = c.text or ""
    word = _label(text, task["expect"])
    return {"id": task["id"], "final": text, "ok": word == task["expect"], "expect": task["expect"], "word": word}

def run_all(*, target="solution", settings=None, fixture_set=None):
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
