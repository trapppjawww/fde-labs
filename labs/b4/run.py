#!/usr/bin/env python3
"""Run five sessions of a target policy, then hidden e2e tests.

  python run.py --target solution
  python run.py --target solution --set holdout
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from runtime.runner import run_sessions  # noqa: E402


def run(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    pack = LAB / "data" / dataset
    work = LAB / "runs" / "workspaces" / dataset / target
    policy = load(LAB, "policy", target).Policy()
    summary = run_sessions(policy, pack, work)
    summary["target"] = target
    load(LAB, "report", target).render(summary, dashboard)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--set", dest="dataset", default="practice", choices=("practice", "holdout"))
    ap.add_argument("--out", default=str(LAB / "runs" / "results.json"))
    ap.add_argument("--dashboard", default=str(LAB / "runs" / "report.html"))
    args = ap.parse_args(argv)
    target = args.target or target_name()
    summary = run(target, args.dataset, Path(args.out), Path(args.dashboard))
    print(
        f"{args.dataset} target={target}: "
        f"e2e {summary['e2e_passed']}/{summary['e2e_total']} "
        f"in {summary['session_count']} sessions, "
        f"{summary['tokens']} lab tokens, one_shot={summary['one_shot']}"
    )
    return 0 if summary["e2e_passed"] == summary["e2e_total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
