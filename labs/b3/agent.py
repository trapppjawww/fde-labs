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
SYSTEM = 'You read a short note about prompt cache and compaction. Reply with only the short label requested. Do not add other words if you can help it.'

T1 = 'FICTIONAL DATA. Invented for the B3 lab. No real personal data.\nA compaction policy kept the system prompt and tool schemas identical across turns, including project memory from AGENTS.md. The prefix did not change, so later turns were cache hits. A naive policy that rewrote the system prompt every turn had a turn hit rate of 0.\nQuestion: Did the reference policy keep cache hits? Answer HITS or MISS.\n'
T2 = 'FICTIONAL DATA. Invented for the B3 lab. No real personal data.\nThe uncompacted baseline ran out of lab-token budget on a long task and did not answer the desk code. The reference policy compacted after a threshold, kept notes and the exact prefix, and answered the desk code. Both kept a stable prefix; only the compacted run finished the long task.\nQuestion: Who finished the long task under the budget? Answer COMPACT or UNCOMPACTED.\n'
TASKS = [
    {"id": 'cache', "prompt": T1, "expect": 'hits'},
    {"id": 'long', "prompt": T2, "expect": 'compact'},
]

def _label(text, expect):
    low = (text or "").lower()
    if expect == "hits":
        if low.strip().startswith("hits") or ("hits" in low and "miss" not in low):
            return "hits"
        if "miss" in low and "hits" not in low:
            return "miss"
        return ""
    if low.strip().startswith("compact") or ("compact" in low and "uncompacted" not in low):
        return "compact"
    if "uncompacted" in low and "compact" not in low.replace("uncompacted", ""):
        return "uncompacted"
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
