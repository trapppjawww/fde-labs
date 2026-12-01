#!/usr/bin/env python3
"""Optional paired review of an executive readout and an engineering note. Not graded. Not in CI.

  python roleplay.py --stub exec.md eng.md
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
NOTICE = "FICTIONAL DATA. Invented for the field-craft labs. No real personal data."


def stub_review(exec_text: str, eng_text: str) -> str:
    e, g = exec_text.lower(), eng_text.lower()
    lines = [NOTICE, "Stub paired review (no model). This is not a grade.", ""]
    lines.append("- Executive page names a decision: " + ("yes" if any(w in e for w in ("recommend", "ask", "decision", "we should")) else "not obviously"))
    lines.append("- Executive page stays short on implementation: " + ("risk — too many component names" if e.count("api") + e.count("json") > 4 else "ok, or at least not a design doc"))
    lines.append("- Engineering page names constraints (union / on-prem): " + ("yes" if "union" in g and ("on-prem" in g or "local" in g or "on prem" in g) else "not obviously"))
    lines.append("- Both documents agree this is a demo date, not a launch: " + ("yes" if "demo" in e and "demo" in g else "check the 2026-12-16 wording"))
    lines.append("\nScore yourself with the F3 rubric: clarity, accuracy, decision-readiness.")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("exec_doc", nargs="?")
    ap.add_argument("eng_doc", nargs="?")
    ap.add_argument("--stub", action="store_true")
    args = ap.parse_args()
    print(NOTICE)
    if not (args.exec_doc and args.eng_doc):
        print("Usage: python roleplay.py [--stub] executive.md engineering.md")
        return 0
    exec_text = Path(args.exec_doc).read_text(encoding="utf-8")
    eng_text = Path(args.eng_doc).read_text(encoding="utf-8")
    if args.stub or True:
        # Model path is available, but --stub is the default $0 review.
        if not args.stub:
            sys.path.insert(0, str(LAB))
            try:
                from labkit import complete
                from labkit.config import load_settings

                system = (
                    f"{NOTICE}\nYou review two documents about the same fictional project: "
                    "an executive readout and an engineering design note. Comment on clarity, "
                    "accuracy, and whether a decision is possible. Flag depth that is in the wrong room."
                )
                c = complete(
                    [{"role": "user", "content": "EXECUTIVE:\n" + exec_text + "\n\nENGINEERING:\n" + eng_text}],
                    system=system,
                    max_tokens=400,
                    temperature=0.2,
                    settings=load_settings(LAB),
                    lab_dir=LAB,
                )
                print((c.text or "").strip())
                return 0
            except Exception as exc:  # noqa: BLE001
                print(f"(model error: {exc})\nFalling back to --stub.\n")
        print(stub_review(exec_text, eng_text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
