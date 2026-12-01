#!/usr/bin/env python3
"""Run YOUR sync once against the local mock APIs and show every request. $0, no keys, no internet.

  python run.py                      # clean run
  python run.py --plan "slow and lossy"   # one of data/faults_dev.json's plans
  python run.py --target solution    # the reference
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from mocks.grade import clients, problems  # noqa: E402
from mocks.server import MockWorld  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--plan", default=None, help="name of a plan in data/faults_dev.json")
    a = ap.parse_args()
    target = a.target or target_name()
    rules = []
    if a.plan:
        plans = {p["name"]: p["rules"] for p in json.loads((LAB / "data" / "faults_dev.json").read_text())["plans"]}
        if a.plan not in plans:
            print(f"unknown plan; pick one of: {', '.join(plans)}")
            return 2
        rules = plans[a.plan]
    conn, syn = load(LAB, "connector", target=target), load(LAB, "sync", target=target)
    with MockWorld(rules) as w:
        hd, crm = clients(w, conn, sleeps=[], timeout=0.3)
        try:
            rep = syn.sync_escalations(hd, crm)
            print(f"report: {rep.summary()}")
        except Exception as e:  # noqa: BLE001
            print(f"sync raised {type(e).__name__}: {e}")
        st = w.state()
        print(f"\n{len(st['requests'])} requests:")
        for r in st["requests"]:
            print(f"  {r['service']:8} {r['method']:5} {r['status']}  {r['path']}")
        p = problems(st)
        print("\nresult: " + ("correct: one case per open escalation, nothing duplicated" if not p else
                              f"{len(p)} problem(s):\n  - " + "\n  - ".join(p[:12])))
    return 0 if not p else 1


if __name__ == "__main__":
    raise SystemExit(main())
