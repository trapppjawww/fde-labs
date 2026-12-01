#!/usr/bin/env python3
"""e1 harness.

  python check.py        # grade YOUR connector + sync: tests, docs errata, sealed fault plans
  python check.py --ci   # CI: setup + the reference solution against the same checks, $0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import errata  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import load  # noqa: E402
from mocks.grade import run_plan  # noqa: E402


def errata_check(target: str) -> Result:
    p = errata.problems(LAB / target / "docs_errata.md")
    return Result("docs errata: the four real differences", not p, "; ".join(p) or "complete")


def holdout_check(target: str) -> list[Result]:
    conn, syn = load(LAB, "connector", target=target), load(LAB, "sync", target=target)
    out = []
    for plan in json.loads((LAB / "data" / "faults_holdout.json").read_text())["plans"]:
        try:
            p = run_plan(plan, conn, syn)
        except Exception as e:  # noqa: BLE001
            p = [f"{type(e).__name__}: {e}"[:200]]
        out.append(Result(f"sealed fault plan: {plan['name']}", not p, "; ".join(p[:2]) or "no duplicates, nothing missing"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else "starter"
    print("e1 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [run_tests(LAB, target, name="connector, client and sync tests"),
                                   errata_check(target)] + holdout_check(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
