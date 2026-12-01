#!/usr/bin/env python3
"""Run the naive baseline and a context policy on one archive.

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
from runtime import run_task  # noqa: E402
from starter.policy import Policy as NaivePolicy  # noqa: E402


def load_set(name: str) -> tuple[dict, Path]:
    root = LAB / "data" / name
    return json.loads((root / "task.json").read_text(encoding="utf-8")), root / "archive.json"


def run_pair(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    task, archive = load_set(dataset)
    naive = run_task(NaivePolicy(), archive, task, label="naive")
    policy = load(LAB, "policy", target).Policy()
    budgeted = run_task(policy, archive, task, label=getattr(policy, "name", target))
    summary = {
        "notice": task.get("notice"),
        "task": task.get("id"),
        "set": dataset,
        "target": target,
        "naive": naive,
        "budgeted": budgeted,
    }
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
    summary = run_pair(target, args.dataset, Path(args.out), Path(args.dashboard))
    b, n = summary["budgeted"], summary["naive"]
    print(
        f"{args.dataset} target={target}: "
        f"budgeted {b['successes']}/{b['total']} in {b['tokens_used']} lab tokens; "
        f"naive {n['successes']}/{n['total']} in {n['tokens_used']} lab tokens"
        + ("" if b.get("under_budget") else " (OVER BUDGET)")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
