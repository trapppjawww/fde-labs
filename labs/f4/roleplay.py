#!/usr/bin/env python3
"""Optional post-demo Q&A with a fictional stakeholder. Not graded. Not in CI.

  python roleplay.py --stub
  python roleplay.py --stub --question "What if the internet is down during the council demo?"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
NOTICE = "FICTIONAL DATA. Invented for the field-craft labs. No real personal data."
QUESTIONS = [
    "The form parser misses a box. What does the clerk see, live, in front of the council?",
    "Ivo asks if this emails the applicant automatically. What do you say?",
    "The laptop cannot reach a hosted API. Does the demo still stand?",
    "Quin asks whether the spreadsheet macro is going away this week.",
]


def stub_answer(question: str) -> str:
    q = question.lower()
    if "email" in q or "mail" in q:
        return "No unattended outbound email. The demo shows a draft notice that waits for a clerk. That is the union rule, not a missing feature."
    if "api" in q or "internet" in q or "hosted" in q or "offline" in q or "down" in q:
        return "The slice is local. If a hosted API is down, the demo should still run. If it cannot, the demo was not de-risked."
    if "macro" in q or "spreadsheet" in q or "quin" in q:
        return "The macro stays as a fallback. The first slice helps intake; it does not rip out the thing that already does 40% of the work."
    if "miss" in q or "fail" in q or "wrong" in q or "parser" in q or "error" in q:
        return "Show the failure path: the clerk sees a draft, can edit it, and nothing is committed until they accept. A live miss is a talking point, not a crash."
    return "Stay inside the scoped slice. Repeat the constraints (on-prem, clerk approval, demo not launch) and offer to show that path rather than promising a new feature."


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stub", action="store_true")
    ap.add_argument("--question", default="")
    args = ap.parse_args()
    print(NOTICE)
    print("Read demo-brief.md, practice a five-minute demo, then use these questions.\n")
    questions = [args.question] if args.question else QUESTIONS
    if args.stub or not args.question:
        for q in questions:
            print(f"Q: {q}")
            print(f"A (practice, not a grade): {stub_answer(q)}\n")
        if not args.stub and args.question:
            pass
        return 0
    sys.path.insert(0, str(LAB))
    try:
        from labkit import complete
        from labkit.config import load_settings

        system = (
            f"{NOTICE}\nYou are a sceptical but fair stakeholder at fictional Hearth & Tally. "
            "Ask or follow up sharply. Do not accept a demo that hides the failure path."
        )
        c = complete(
            [{"role": "user", "content": args.question}],
            system=system,
            max_tokens=180,
            temperature=0.2,
            settings=load_settings(LAB),
            lab_dir=LAB,
        )
        print((c.text or "").strip())
    except Exception as exc:  # noqa: BLE001
        print(f"(model error: {exc})\nTry --stub.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
