#!/usr/bin/env python3
"""Compare two trace dumps and print the regression your diagnose.py reports.

  python debug.py                                  # practice: data/baseline.json vs data/incident.json
  python debug.py --holdout                        # the sealed incident (what check.py grades)
  python debug.py --baseline runs/traces.json --incident runs/incident.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.target import load, target_name  # noqa: E402
from otel import load_traces  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--baseline", default=str(LAB / "data" / "baseline.json"))
    ap.add_argument("--incident", default=None)
    ap.add_argument("--holdout", action="store_true")
    a = ap.parse_args()
    incident = a.incident or str(LAB / "data" / ("incident_holdout.json" if a.holdout else "incident.json"))
    diag = load(LAB, "diagnose", target=a.target or target_name())
    report = diag.find_regression(load_traces(a.baseline), load_traces(incident))
    print(json.dumps(report, indent=2))
    return 0 if report.get("span_name") else 1


if __name__ == "__main__":
    raise SystemExit(main())
