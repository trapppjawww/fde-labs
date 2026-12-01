#!/usr/bin/env python3
"""c2 harness.

  python check.py        # grade YOUR dataset against the review rubric
  python check.py --ci   # CI: setup + tests + the reference golden set, $0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import dataset  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import target_name  # noqa: E402


def rubric_check(target: str) -> Result:
    r = dataset.evaluate(LAB / target, LAB)
    counts = r["counts"]
    detail = (f"{r['n']} cases, {counts.get('organic_failures', 0)} organic failures, "
              f"splits={counts.get('splits')}"
              + ("; " + "; ".join(r["problems"]) if r["problems"] else ""))
    return Result("dataset review rubric", r["ok"], detail)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else target_name()
    print("c2 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="pool and dataset-rubric tests"),
        rubric_check(target),
    ]
    ok = print_results(results)
    if ok:
        print("\nAll required checks pass.")
    else:
        print("\nSome checks failed; see FAIL lines above.")
        print("Edit starter/dataset.json and starter/cases.jsonl (see the README rubric).")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
