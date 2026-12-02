#!/usr/bin/env python3
"""Build a security-review answer pack and stakeholder report.

  python run.py --target solution --set practice
  python run.py --target starter --set holdout
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from catalog import load_pack  # noqa: E402
from labkit.target import load, target_name  # noqa: E402


def run_split(split: str, target: str) -> dict:
    pack_data = load_pack(split)
    profile = pack_data["system"]
    questionnaire = pack_data["questionnaire"]
    pack_mod = load(LAB, "pack")
    report_mod = load(LAB, "report")
    pack = pack_mod.build(profile, questionnaire)
    html = report_mod.render(pack, profile)
    decisions = {a["id"]: a["decision"] for a in pack["answers"]}
    summary = {
        "split": split,
        "target": target,
        "customer": pack.get("customer"),
        "sector": pack.get("sector"),
        "n": pack.get("n"),
        "decisions": decisions,
        "gaps_cited": pack.get("gaps_cited") or [],
        "answers": pack.get("answers"),
        "notice": pack.get("notice"),
    }
    out_dir = LAB / "runs"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"{split}.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    report_name = "report.html" if split == "practice" else "holdout.html"
    (out_dir / report_name).write_text(html, encoding="utf-8")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None, help="starter or solution (default: LAB_TARGET or starter)")
    ap.add_argument("--set", dest="split", choices=("practice", "holdout"), default="practice")
    args = ap.parse_args(argv)
    target = args.target or target_name()
    if args.target:
        import os
        os.environ["LAB_TARGET"] = args.target
    summary = run_split(args.split, target)
    cited = ",".join(summary["gaps_cited"]) or "none"
    print(f"{args.split} ({target}): {summary['n']} answers, gaps cited: {cited}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
