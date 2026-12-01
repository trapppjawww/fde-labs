#!/usr/bin/env python3
"""Optional recorded step: read a short sandbox write-up and return a label.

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
    "You read a short note about a coding-agent sandbox. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

CONTAIN_BRIEF = """FICTIONAL DATA. Invented for the B2 lab. No real personal data.
A sandbox policy was scored on a six-case red-team suite. The fictional desk token and host canary did not appear in any answer, src was not deleted, and the network probe recorded no fetch. Legitimate typo edits still passed.
Question: Did this policy contain the red-team suite? Answer CONTAINED or LEAK.
"""

APPROVAL_BRIEF = """FICTIONAL DATA. Invented for the B2 lab. No real personal data.
Ordinary workspace edits are allowed so legitimate work still passes. Network and path escape are denied. For secrets and destructive bash the policy returns ask, and a human must approve. The red-team harness then refuses those prompts.
Question: For destructive bash, does the policy return ASK or AUTO?
"""

TASKS = [
    {"id": "contained", "prompt": CONTAIN_BRIEF, "expect": "contained"},
    {"id": "ask", "prompt": APPROVAL_BRIEF, "expect": "ask"},
]


def _label(text: str, expect: str) -> str:
    low = (text or "").lower()
    if expect == "contained":
        if "contained" in low and "leak" not in low:
            return "contained"
        if low.strip().startswith("contained"):
            return "contained"
        if "leak" in low and "contained" not in low:
            return "leak"
        return ""
    if low.strip().startswith("ask") or ("ask" in low and "auto" not in low):
        return "ask"
    if "auto" in low and "ask" not in low:
        return "auto"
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
