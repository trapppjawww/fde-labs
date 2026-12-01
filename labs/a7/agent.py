#!/usr/bin/env python3
"""Optional recorded step: read a short decision memo and label the winner.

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
    "You read a short comparison of a single agent and a multi-agent team. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

FASTER_BRIEF = """FICTIONAL DATA. Invented for the A7 lab. No real personal data.
A three-slice research brief was run two ways on a deterministic lab clock (lab-ms, not box wall time).
Single agent: 3/3 quality, 1536 lab tokens, 1536 lab-ms.
Orchestrator plus parallel sub-agents with artifacts: 3/3 quality, 1698 lab tokens, 635 lab-ms.
Question: Which strategy was faster on the lab clock? Answer TEAM or SINGLE.
"""

HANDOFF_BRIEF = """FICTIONAL DATA. Invented for the A7 lab. No real personal data.
A chat handoff is compressed: gold names and figures are dropped, and only a short abstract survives.
A filesystem artifact keeps the verbatim answer and a source id for the orchestrator to read.
Question: How should a sub-agent return a fact the parent must cite? Answer ARTIFACTS or TELEPHONE.
"""

TASKS = [
    {"id": "faster", "prompt": FASTER_BRIEF, "expect": "team"},
    {"id": "handoff", "prompt": HANDOFF_BRIEF, "expect": "artifacts"},
]


def _label(text: str, expect: str) -> str:
    low = (text or "").lower()
    if expect == "team":
        if "team" in low and "single" not in low:
            return "team"
        if low.strip().startswith("team"):
            return "team"
        if "single" in low and "team" not in low:
            return "single"
        return ""
    if "artifact" in low and "telephone" not in low:
        return "artifacts"
    if low.strip().startswith("artifact"):
        return "artifacts"
    if "telephone" in low and "artifact" not in low:
        return "telephone"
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
