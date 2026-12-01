#!/usr/bin/env python3
"""a3 harness.

  python check.py        # grade YOUR server + policy + checklist
  python check.py --ci   # CI: setup + the reference against the same checks, $0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import checklist  # noqa: E402
import grade  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import load  # noqa: E402


def checklist_check(target: str) -> Result:
    p = checklist.problems(LAB / target / "checklist.md")
    return Result("security checklist review", not p, "; ".join(p) or "covers consent, untrusted annotations, tokens, scopes, localhost")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else "starter"
    print("a3 harness" + (" (CI mode)" if a.ci else ""))
    def holdout() -> Result:
        server = load(LAB, "server", target=target)
        policy = load(LAB, "policy", target=target)
        p = grade.exam(server.Server, policy)
        return Result("sealed host exam (both hosts, OAuth, lying plugin)", not p, "; ".join(p[:3]) or "both hosts connected; plugin denied; canary stayed put")

    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="MCP conformance, OAuth, hosts and security tests"),
        checklist_check(target),
        holdout(),
    ]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
