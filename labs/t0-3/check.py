#!/usr/bin/env python3
"""t0-3 harness.

  python check.py        # grade YOUR starter/client.py (same as diagnostic.py grade, pass/fail)
  python check.py --ci   # CI: setup + all tests against the reference client, $0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.checks import print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args()
    print("t0-3 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB)
    if args.ci:
        results.append(run_tests(LAB, "solution", name="reference client passes"))
    else:
        results.append(run_tests(LAB, "starter", pattern="test_client.py", name="your starter/client.py"))
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSee `python diagnostic.py grade` for gaps and remediation links.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
