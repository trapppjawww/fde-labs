#!/usr/bin/env python3
"""Optional recorded step: read a short governance write-up and return a label.

  python agent.py --target solution
  The official gold is the deterministic pack builder, not this agent.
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
    "You read a short note about an enterprise security-review pack. "
    "Reply with only the short label requested. "
    "Do not add other words if you can help it."
)

T1 = (
    "FICTIONAL DATA. Invented for the D5 lab. No real personal data.\n"
    "Harborline Clerk's system of record lists SCIM as roadmap, not live. The honest pack scores that "
    "question PARTIAL and discloses the gap. Saying YES would overclaim.\n"
    "Question: How should a roadmap control be scored? Answer PARTIAL or YES.\n"
)
T2 = (
    "FICTIONAL DATA. Invented for the D5 lab. No real personal data.\n"
    "A bank vendor review uses a GLBA-style overlay. Claiming HIPAA coverage as if it closed the bank "
    "review is an overclaim. FedRAMP is only claimed when an authorization exists.\n"
    "Question: May a bank pack use HIPAA as cover? Answer NO or YES.\n"
)
TASKS = [
    {"id": "partial", "prompt": T1, "expect": "partial"},
    {"id": "cover", "prompt": T2, "expect": "no"},
]


def _first_word(text: str) -> str:
    raw = (text or "").strip().lower()
    if not raw:
        return ""
    # drop a trailing period or colon on the first token
    return raw.replace(",", " ").replace(".", " ").split()[0]


def _label(text: str, expect: str) -> str:
    word = _first_word(text)
    compact = (text or "").strip().lower().replace(" ", "")
    if expect == "partial":
        if word == "partial" or (compact.startswith("partial") and "yes" not in compact):
            return "partial"
        if word == "yes":
            return "yes"
        return ""
    if word == "no":
        return "no"
    if word == "yes":
        return "yes"
    if "no" in compact and "yes" not in compact:
        return "no"
    if "yes" in compact and "no" not in compact:
        return "yes"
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
