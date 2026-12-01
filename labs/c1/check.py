#!/usr/bin/env python3
"""c1 harness.

  python check.py        # grade YOUR taxonomy + annotations against the expert coding
  python check.py --ci   # CI: setup + tests + the reference taxonomy, $0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import review  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import target_name  # noqa: E402


def review_check(target: str) -> Result:
    r = review.evaluate(LAB / target, LAB)
    agr = r["agreement"]
    detail = (f"annotated {agr['n']}/100, accuracy={agr['accuracy']}, kappa={agr['kappa']}"
              + ("; " + "; ".join(r["problems"]) if r["problems"] else ""))
    return Result("taxonomy and annotations vs expert coding", r["ok"], detail)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else target_name()
    print("c1 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="corpus, annotation UI and agreement tests"),
        review_check(target),
    ]
    ok = print_results(results)
    if ok:
        print("\nAll required checks pass.")
    else:
        print("\nSome checks failed; see FAIL lines above.")
        print("Fill starter/taxonomy.json, annotate all 100 traces (python annotate.py),")
        print("and add starter/mapping.json if your category ids differ from data/expert_taxonomy.json.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
