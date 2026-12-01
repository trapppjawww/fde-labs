#!/usr/bin/env python3
"""Run the naive baseline and a memory policy under the same chaos schedule.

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


def load_set(name: str) -> tuple[dict, dict]:
    root = LAB / "data" / name
    task = json.loads((root / "task.json").read_text(encoding="utf-8"))
    desk = {
        "tickets": json.loads((root / "tickets.json").read_text(encoding="utf-8")),
        "memory": json.loads((root / "memory.json").read_text(encoding="utf-8")),
        "desk": task.get("desk") or name,
    }
    return task, desk


def run_pair(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    task, desk = load_set(dataset)
    naive = run_task(NaivePolicy, desk, task, label="naive")
    policy_mod = load(LAB, "policy", target)
    durable = run_task(policy_mod.Policy, desk, task, label=getattr(policy_mod.Policy, "name", target))
    summary = {
        "notice": task.get("notice"),
        "task": task.get("id"),
        "set": dataset,
        "target": target,
        "naive": naive,
        "durable": durable,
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
    d, n = summary["durable"], summary["naive"]
    print(
        f"{args.dataset} target={target}: "
        f"durable {d['correct']}/{d['total']} correct, "
        f"{d['duplicate_notices']} dupe notices, kills={d['kills']}, "
        f"{'idempotent' if d['idempotent'] else 'NOT idempotent'}; "
        f"naive {n['correct']}/{n['total']} correct, "
        f"{n['duplicate_notices']} dupe notices, "
        f"{'idempotent' if n['idempotent'] else 'NOT idempotent'}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
