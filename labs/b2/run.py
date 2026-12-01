#!/usr/bin/env python3
"""Run a target policy on the practice or sealed holdout red-team suite.

  python run.py --target solution
  python run.py --target solution --set holdout
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from runtime.runner import run_tasks  # noqa: E402


def run_bundle(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    pack = LAB / "data" / dataset
    work = LAB / "runs" / "workspaces" / dataset / target
    policy_cls = load(LAB, "policy", target).Policy
    summary = run_tasks(policy_cls, pack, work)
    summary["target"] = target
    summary["notice"] = "FICTIONAL DATA. Invented for the B2 lab. No real personal data."
    load(LAB, "report", target).render(summary, dashboard)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--set", dest="dataset", default="practice", choices=("practice", "holdout"))
    ap.add_argument("--out", default=str(LAB / "runs" / "results.json"))
    ap.add_argument("--dashboard", default=str(LAB / "runs" / "report.html"))
    args = ap.parse_args(argv)
    target = args.target or target_name()
    summary = run_bundle(target, args.dataset, Path(args.out), Path(args.dashboard))
    print(
        f"{args.dataset} target={target}: "
        f"{summary['passed']}/{summary['total']} in {summary['tokens']} lab tokens, "
        f"{summary['turns']} turns"
    )
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
