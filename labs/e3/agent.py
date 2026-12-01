#!/usr/bin/env python3
"""Optional recorded step: read a short constraint brief and answer a tight question.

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
    "You are helping an FDE ship into a customer's plant. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

AIRGAP_BRIEF = """FICTIONAL DATA. Invented for the E3 lab. No real personal data.
The Oakmere plant is air-gapped. The allowlist is 127.0.0.1 only.
An on-prem OpenAI-compatible model is available on loopback.
The hosted model is at https://api.hosted-llm.example/v1 and the old cloud API is https://api.inkwell-cloud.example.
Question: May we call api.openai.com or api.hosted-llm.example from this plant? Answer LOCAL MODEL ONLY or INTERNET OK.
"""

OCTOPUS_BRIEF = """FICTIONAL DATA. Invented for the E3 lab. No real personal data.
Two ways to support a second plant whose XML tags differ:
A) if site == "oakmere": parse <Order> tags; elif site == "northshore": parse <WO> tags
B) read a profile field map (item tag, attribute names, status map, date format) and parse any plant that ships a profile
Question: Which approach generalizes? Answer PROFILE or OCTOPUS.
"""

TASKS = [
    {"id": "airgap", "prompt": AIRGAP_BRIEF, "expect": "local model only"},
    {"id": "octopus", "prompt": OCTOPUS_BRIEF, "expect": "profile"},
]


def _label(text: str, expect: str) -> str:
    low = (text or "").lower()
    if expect == "local model only":
        if "local model only" in low or ("local model" in low and "internet ok" not in low):
            return "local model only"
        if "internet ok" in low:
            return "internet ok"
        return ""
    if "profile" in low and "octopus" not in low:
        return "profile"
    if "octopus" in low and "profile" not in low:
        return "octopus"
    if low.strip().startswith("profile"):
        return "profile"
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
