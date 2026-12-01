#!/usr/bin/env python3
"""Optional sponsor review of a scope doc. Not graded. Not run in CI.

  python roleplay.py --stub path/to/scope.md
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python roleplay.py path/to/scope.md
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
NOTICE = "FICTIONAL DATA. Invented for the field-craft labs. No real personal data."
CHECKS = [
    ("problem", "Does it state the real problem (night-time re-typing), not the chatbot ask?"),
    ("out-of-scope", "Does it say what is out of scope (unattended email, a production launch on 2026-12-16)?"),
    ("validation", "Are validation criteria eval-backed and observable (time to a correct register row, clerk accept rate)?"),
    ("constraints", "Are the union rule and the $0 hosted-API constraint written down?"),
    ("sequence", "Is there a first slice (intake helper) and a later maybe (anything facing the public)?"),
    ("owners", "Are Maren, Quin, Ivo and the union steward named with a role, not a vague 'the business'?"),
]


def stub_review(text: str) -> str:
    low = text.lower()
    lines = [NOTICE, "Stub sponsor review (no model). This is not a grade.", ""]
    for key, question in CHECKS:
        hit = {
            "problem": "re-type" in low or "retype" in low or "overtime" in low,
            "out-of-scope": "out of scope" in low or "not in scope" in low or "chatbot" in low,
            "validation": "valid" in low or "metric" in low or "eval" in low or "accept" in low,
            "constraints": "union" in low and ("on-prem" in low or "hosted" in low or "budget" in low),
            "sequence": "first" in low or "slice" in low or "phase" in low,
            "owners": "quin" in low and "maren" in low,
        }[key]
        mark = "mentioned" if hit else "not obviously present"
        lines.append(f"- {mark}: {question}")
    lines.append("\nRewrite against the F2 rubric. Ivo will ask what success looks like at the council demo.")
    return "\n".join(lines)


def model_review(text: str) -> str:
    sys.path.insert(0, str(LAB))
    from labkit import complete
    from labkit.config import load_settings

    system = (
        f"{NOTICE}\nYou are Ivo Pence, council liaison at fictional Hearth & Tally. "
        "Review a one-page scope. Be brief. Flag missing validation criteria, missing constraints, "
        "and any promise of a production launch on 16 December 2026. Do not invent real organizations."
    )
    c = complete(
        [{"role": "user", "content": "Please review this scope doc:\n\n" + text}],
        system=system,
        max_tokens=350,
        temperature=0.2,
        settings=load_settings(LAB),
        lab_dir=LAB,
    )
    return (c.text or "").strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("scope", nargs="?", help="path to your scope doc")
    ap.add_argument("--stub", action="store_true")
    args = ap.parse_args()
    print(NOTICE)
    print("Read transcript.md first, write a one-page scope, then pass the file to this script.")
    if not args.scope:
        print("Usage: python roleplay.py [--stub] path/to/scope.md")
        return 0
    text = Path(args.scope).read_text(encoding="utf-8")
    if args.stub:
        print(stub_review(text))
        return 0
    try:
        print(model_review(text))
    except Exception as exc:  # noqa: BLE001
        print(f"(model error: {exc})\nTry --stub for a $0 path with no key.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
