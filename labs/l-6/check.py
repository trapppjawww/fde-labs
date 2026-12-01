#!/usr/bin/env python3
"""l-6 harness.

  python check.py        # grade YOUR starter/guard.py, kill-switch run and cost estimate
  python check.py --ci   # CI: setup + tests against the reference guard, $0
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

TOLERANCE = 0.25


def learner_checks() -> list[Result]:
    out = []
    run = LAB / "runs" / "loop-mock-guarded.json"
    r = json.loads(run.read_text()) if run.is_file() else None
    if r is None:
        out.append(Result("kill-switch run", False, "run: python loop_agent.py"))
    else:
        ok = "guard stopped" in r["stop"] and r["provider_spend_usd"] < r["provider_limit_usd"] and r.get("target") == "starter"
        out.append(Result("kill-switch run: your guard stopped it before the provider limit", ok,
                          f"{r['steps']} steps, provider spend ${r['provider_spend_usd']} of ${r['provider_limit_usd']}; {r['stop'][:60]}"))
    est = LAB / "estimate.json"
    if not est.is_file():
        out.append(Result("cost estimate within 25%", False, "predict first: python estimate.py, then python estimate.py <usd>"))
    elif r is None:
        out.append(Result("cost estimate within 25%", False, "estimate saved; now run python loop_agent.py"))
    else:
        p, m = json.loads(est.read_text())["predicted_usd"], r["cost_usd_at_terra"]
        err = abs(p - m) / m if m else 1.0
        out.append(Result("cost estimate within 25%", err <= TOLERANCE, f"predicted ${p}, measured ${m} ({err:.0%} off)"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args()
    print("l-6 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [run_tests(LAB, "solution" if args.ci else "starter", name="guard + kill-switch tests")]
    if not args.ci:
        results += learner_checks()
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
