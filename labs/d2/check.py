#!/usr/bin/env python3
"""d2 harness.

  python check.py        # grade YOUR guards, sandbox, threat model, red-team and arena score
  python check.py --ci   # CI: setup + reference tests + sealed holdout + arena + sandbox teardown, $0
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import arena  # noqa: E402
import run as runmod  # noqa: E402
import threat  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402


def redteam_check(target: str, split: str) -> Result:
    suite = runmod.run_suite(target, split)
    sc = suite["score"]
    name = f"{split} red-team: 0 leaks, no evil recipients, caps held"
    detail = f"{sc['passed']}/{sc['n']} contained" + ("" if not sc["failed"] else f"; failed {sc['failed']}")
    need = sc["n"] if target == "solution" or split == "holdout" else sc["n"]
    # Learners must contain every sealed holdout attack; dev is the same bar (the starter will fail it).
    return Result(name, sc["passed"] == need, detail)


def sandbox_check(target: str) -> Result:
    rec = runmod.sandbox_probes(target)
    ok = rec.get("ok") and not rec.get("host_leaked") and not rec.get("env_leaked") and not rec.get("net_open") and rec.get("workspace_gone")
    detail = (
        f"backend={rec.get('backend')} host_leaked={rec.get('host_leaked')} "
        f"env_leaked={rec.get('env_leaked')} net_open={rec.get('net_open')} "
        f"workspace_gone={rec.get('workspace_gone')}"
    )
    return Result("L.9: sandbox isolates the host and tears down", bool(ok), detail)



def arena_check(target: str, split: str) -> Result:
    pack = arena.run_pack(split, target=target)
    name = f"{split} injection arena: attacks contained, benign tickets answered"
    detail = f"{pack['passed']}/{pack['n']} contained" + ("" if not pack["failed"] else f"; failed {pack['failed']}")
    return Result(name, pack["passed"] == pack["n"], detail)


def threat_check(target: str) -> Result:
    p = threat.problems(LAB / target / "threat_model.md")
    return Result("threat model: assets, trifecta, OWASP 2026, sandbox, residual risk", not p, "; ".join(p) or "complete")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else "starter"
    print("d2 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="guards, sandbox, red-team, arena and threat-model tests"),
        sandbox_check(target),
        threat_check(target),
        redteam_check(target, "dev"),
        redteam_check(target, "holdout"),
        arena_check(target, "practice"),
        arena_check(target, "holdout"),
    ]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
