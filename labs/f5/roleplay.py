#!/usr/bin/env python3
"""Optional product-manager review of a reuse sketch and product request. Not graded. Not in CI.

  python roleplay.py --stub component.md request.md
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python roleplay.py component.md request.md
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
NOTICE = "FICTIONAL DATA. Invented for the field-craft labs. No real personal data."
CHECKS = [
    ("two-sites", "Does the request cite more than one site (not only Hearth & Tally)?"),
    ("accept", "Is a clerk accept step required in the reusable block, not optional?"),
    ("negative", "Is Hack 3 (no accept step, bad mail merge) used as a counter-example?"),
    ("no-fork", "Is there a way for a new desk to configure names/columns without forking the script?"),
    ("constraints", "Are unattended email and hosted APIs explicitly not in the ask?"),
    ("evidence", "Is there evidence (overtime, steward sign-off, a second site, or the negative case), not only a slogan?"),
]


def stub_review(component: str, request: str) -> str:
    text = (component + "\n" + request).lower()
    lines = [NOTICE, "Stub product review (no model). This is not a grade.", ""]
    hits = {
        "two-sites": "moss bank" in text or "quill street" in text or "second site" in text or "two sites" in text or "three" in text,
        "accept": "accept" in text or "clerk" in text and "approv" in text,
        "negative": "hack 3" in text or "quill" in text or "counter-example" in text or "counter example" in text or "negative" in text,
        "no-fork": "fork" in text or "config" in text or "configure" in text or "without a fork" in text,
        "constraints": ("email" in text or "union" in text) and ("hosted" in text or "on-prem" in text or "local" in text),
        "evidence": "overtime" in text or "steward" in text or "evidence" in text or "signed off" in text,
    }
    for key, question in CHECKS:
        mark = "mentioned" if hits[key] else "not obviously present"
        lines.append(f"- {mark}: {question}")
    lines.append("\nRewrite against the F5 rubric. A product ask with one anecdote is not ready.")
    return "\n".join(lines)


def model_review(component: str, request: str) -> str:
    sys.path.insert(0, str(LAB))
    from labkit import complete
    from labkit.config import load_settings

    system = (
        f"{NOTICE}\nYou are Sasha Wren, a fictional product manager reviewing a field-craft "
        "write-up. Demand evidence from more than one site, a reusable (not forked) building "
        "block, a required clerk-accept step, and a clear 'not in this ask' list. Be brief. "
        "Do not invent a real company."
    )
    c = complete(
        [{"role": "user", "content": "COMPONENT SKETCH:\n" + component + "\n\nPRODUCT REQUEST:\n" + request}],
        system=system,
        max_tokens=350,
        temperature=0.2,
        settings=load_settings(LAB),
        lab_dir=LAB,
    )
    return (c.text or "").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("component", nargs="?")
    ap.add_argument("request", nargs="?")
    ap.add_argument("--stub", action="store_true")
    args = ap.parse_args()
    print(NOTICE)
    print("Read hacks.md, write a reusable-component sketch and a product request, then pass both files.")
    if not (args.component and args.request):
        print("Usage: python roleplay.py [--stub] component.md request.md")
        return 0
    component = Path(args.component).read_text(encoding="utf-8")
    request = Path(args.request).read_text(encoding="utf-8")
    if args.stub:
        print(stub_review(component, request))
        return 0
    try:
        print(model_review(component, request))
    except Exception as exc:  # noqa: BLE001
        print(f"(model error: {exc})\nTry --stub for a $0 path with no key.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
