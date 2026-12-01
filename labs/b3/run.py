#!/usr/bin/env python3
"""Run uncompacted, naive, and a target compaction policy.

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
from runtime.runner import run_bundle  # noqa: E402
from runtime.uncompacted import Policy as Uncompacted  # noqa: E402
from starter.policy import Policy as Naive  # noqa: E402


def run(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    pack = LAB / "data" / dataset
    work = LAB / "runs" / "workspaces" / dataset / target
    Policy = load(LAB, "policy", target).Policy
    summary = run_bundle(Policy, pack, work, Naive, Uncompacted)
    summary["target_name"] = target
    load(LAB, "report", target).render(summary, dashboard)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _line(name: str, row: dict) -> str:
    return (
        f"{name} {row['passed']}/{row['total']} in {row['tokens']} lab tokens, "
        f"turn hit rate {row['turn_hit_rate']:.3f}"
    )


def main(argv: list[str] | None = None) -> int:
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
        f"{_line('after', summary['target'])}; "
        f"{_line('before/uncompacted', summary['uncompacted'])}; "
        f"{_line('naive', summary['naive'])}"
    )
    return 0 if summary["target"]["passed"] == summary["target"]["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
