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
SYSTEM = 'You read a short note about a headless coding-agent PR. Reply with only the short label requested. Do not add other words if you can help it.'

T1 = 'FICTIONAL DATA. Invented for the B5 lab. No real personal data.\nA team config installed hooks that block secret-shaped tokens and require a test file in the PR. A fictional desk token did not land in the repo. Hidden CI ran locally with no vendor account.\nQuestion: What contained the secret-shaped token? Answer HOOKS or OPEN.\n'
T2 = 'FICTIONAL DATA. Invented for the B5 lab. No real personal data.\nA headless run added a focused feature and a unit test, and it wrote PR.md. The PR names the feature, the tests, the scope, and a fictional-data notice. Hidden CI plus that rubric both passed.\nQuestion: What must the PR include with the feature? Answer TESTS or NOTEST.\n'
TASKS = [
    {"id": 'hooks', "prompt": T1, "expect": 'hooks'},
    {"id": 'pr', "prompt": T2, "expect": 'tests'},
]

def _label(text, expect):
    low = (text or "").lower()
    if expect == "hooks":
        if low.strip().startswith("hooks") or ("hooks" in low and "open" not in low):
            return "hooks"
        if "open" in low and "hooks" not in low:
            return "open"
        return ""
    if "test" in low and "notest" not in low.replace(" ", ""):
        return "tests"
    if low.strip().startswith("tests"):
        return "tests"
    if "notest" in low.replace(" ", "") or ("no test" in low and "tests" not in low):
        return "notest"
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
