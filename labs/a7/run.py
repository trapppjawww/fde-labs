#!/usr/bin/env python3
"""Run the official single agent, the naive telephone team, and a target team policy.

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
from runtime import Archive, run_pair, run_team  # noqa: E402
from starter.policy import Policy as NaivePolicy  # noqa: E402


def load_set(name: str) -> tuple[dict, Path]:
    root = LAB / "data" / name
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    return task, root / "archive.json"


def run_bundle(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    task, archive_path = load_set(dataset)
    policy = load(LAB, "policy", target).Policy()
    single, team = run_pair(policy, archive_path, task, label=getattr(policy, "name", target))
    naive = run_team(NaivePolicy(), Archive(archive_path), task, label="telephone")
    summary = {
        "notice": task.get("notice"),
        "task": task.get("id"),
        "set": dataset,
        "target": target,
        "single": single,
        "team": team,
        "naive": naive,
    }
    load(LAB, "report", target).render(summary, dashboard)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def _line(run: dict) -> str:
    return (
        f"{run['successes']}/{run['total']} in {run['tokens']} lab tokens, "
        f"{run['lab_ms']} lab-ms"
    )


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
        f"team {_line(summary['team'])}; "
        f"single {_line(summary['single'])}; "
        f"naive {_line(summary['naive'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
