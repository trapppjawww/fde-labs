#!/usr/bin/env python3
"""Run the frozen agent in cloud-demo mode or in the air-gapped plant.

  python run.py --target solution                 # practice plant, air-gapped
  python run.py --target solution --set holdout
  python run.py --mode cloud --target solution    # show the frozen agent still works on JSON
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from change_control import snapshot  # noqa: E402
from cloud.agent import Environment, run_tasks  # noqa: E402
from cloud.lookup import RestLookup  # noqa: E402
from cloud.models import HttpModel  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from runtime import airgap, start  # noqa: E402
from runtime.model_stub import reply_for  # noqa: E402


def _load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _cloud_orders(expected: dict) -> list[dict]:
    return [
        {
            "order_id": r["order_id"],
            "customer": r["customer"],
            "email": r["email"],
            "status": r["status"],
            "eta": r["eta"],
        }
        for r in expected["results"]
        if r.get("ok")
    ]


def run_cloud(dataset: str, dest: Path) -> dict:
    expected = _load_json(LAB / "data" / dataset / "expected.json")
    tasks = _load_json(LAB / "data" / dataset / "tasks.json")
    svc = start(cloud_orders=_cloud_orders(expected))
    try:
        env = Environment(
            model=HttpModel(base_url=svc.endpoints["model_base_url"], model="onprem-tiny"),
            lookup=RestLookup(base_url=svc.endpoints["cloud_base_url"]),
            site="cloud-demo",
        )
        results = run_tasks(env, tasks)
    finally:
        svc.close()
    summary = {
        "notice": "FICTIONAL DATA. Invented for the E3 lab. No real personal data.",
        "mode": "cloud",
        "set": dataset,
        "results": results,
        "counts": {"tasks": len(results), "ok": sum(1 for r in results if r.get("ok"))},
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def run_airgap(target: str, dataset: str, dest: Path, report: Path) -> dict:
    profile = _load_json(LAB / "data" / dataset / "profile.json")
    tasks = _load_json(LAB / "data" / dataset / "tasks.json")
    export = LAB / "data" / dataset / "export.xml"
    allow = load(LAB, "profile", target).allow_hosts(profile)
    before = snapshot(LAB)
    svc = start(export_path=export)
    try:
        with airgap(allow) as netlog:
            summary = load(LAB, "deploy", target).run(profile, svc.endpoints, tasks, report)
        summary = dict(summary)
        summary["mode"] = "airgap"
        summary["set"] = dataset
        summary["network_log"] = netlog
        summary["change_control_before"] = before
    finally:
        svc.close()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--set", dest="dataset", default="practice", choices=("practice", "holdout"))
    ap.add_argument("--mode", default="airgap", choices=("airgap", "cloud"))
    ap.add_argument("--out", default=str(LAB / "runs" / "results.json"))
    ap.add_argument("--dashboard", default=str(LAB / "runs" / "report.html"))
    args = ap.parse_args(argv)
    target = args.target or target_name()
    dest, report = Path(args.out), Path(args.dashboard)
    if args.mode == "cloud":
        summary = run_cloud(args.dataset, dest)
    else:
        summary = run_airgap(target, args.dataset, dest, report)
    counts = summary.get("counts") or {}
    print(f"{args.mode} {args.dataset} target={target}: {counts}")
    # Touch the stub so a dry import of run.py stays meaningful in tests.
    _ = reply_for
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
