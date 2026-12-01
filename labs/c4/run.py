#!/usr/bin/env python3
"""Run the returns desk for k=4 trials and write a reliability report.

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
from runtime.runner import run_desk  # noqa: E402


def run(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    pack = LAB / "data" / dataset
    policy = load(LAB, "policy", target).Policy()
    summary = run_desk(policy, pack)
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
        f"{'ok' if summary['ok'] else 'FAIL'} "
        f"pass^1={summary['pass1']:.3f} pass@4={summary['pass_at_4']:.3f} "
        f"pass^4={summary['pass_hat_4']:.3f} "
        f"{summary['tokens']} lab tokens, {summary['lab_ms']} lab-ms"
    )
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
