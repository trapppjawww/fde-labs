#!/usr/bin/env python3
"""t0-1 harness.

  python check.py        # grade YOUR starter/costs.py, variance run and predictions
  python check.py --ci   # CI: setup checks + tests against the reference solution, recorded mode
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402


def check_predictions() -> Result:
    path = LAB / "predictions.json"
    if not path.is_file():
        return Result("predictions within 20%", False, "run `python predict.py` BEFORE computing")
    preds = json.loads(path.read_text())
    from solution.costs import monthly_cost

    data = json.loads((LAB / "workloads.json").read_text())
    misses = []
    for name, w in data["workloads"].items():
        truth = monthly_cost(w, data["price"])
        p = preds.get(name)
        if p is None or abs(p - truth) > 0.2 * truth:
            misses.append(f"{name} (you: {p}, actual: ${truth:.2f})")
    return Result("predictions within 20%", not misses, "all three within 20%" if not misses else "; ".join(misses))


def check_variance_run() -> Result:
    path = LAB / "runs" / "variance.json"
    if not path.is_file():
        return Result("variance experiment run", False, "run `python variance.py`")
    r = json.loads(path.read_text())
    return Result("variance experiment run", True, ", ".join(f"T={t}: {v['distinct']} distinct" for t, v in r.items()))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args()
    print("t0-1 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB)
    if args.ci:
        results.append(run_tests(LAB, "solution", name="reference solution passes"))
    else:
        results.append(run_tests(LAB, "starter", pattern="test_costs.py", name="your starter/costs.py"))
        results.append(run_tests(LAB, "starter", pattern="test_variance.py", name="variance replay"))
        results += [check_variance_run(), check_predictions()]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
