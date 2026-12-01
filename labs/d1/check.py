#!/usr/bin/env python3
"""d1 harness.

  python check.py        # grade YOUR instrumentation + diagnosis + L.8 export + root-cause note
  python check.py --ci   # CI: setup + reference tests + sealed incident, $0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import note  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import load  # noqa: E402
from otel import load_traces  # noqa: E402

HOLDOUT_SPAN = "execute_tool lookup_invoice"


def diagnose_check(target: str, *, holdout: bool) -> Result:
    name = "sealed incident: you named the span that got slower" if holdout else \
        "practice incident: you named the span that got slower"
    diag = load(LAB, "diagnose", target=target)
    incident = LAB / "data" / ("incident_holdout.json" if holdout else "incident.json")
    r = diag.find_regression(load_traces(LAB / "data" / "baseline.json"), load_traces(incident))
    if holdout:
        ok = r.get("span_name") == HOLDOUT_SPAN and (r.get("ratio") or 0) >= 50
        detail = f"got {r.get('span_name')!r} at {r.get('ratio')}×" + ("" if ok else f"; want {HOLDOUT_SPAN} at ≥50×")
    else:
        ok = r.get("span_name") == "execute_tool lookup_order" and (r.get("ratio") or 0) >= 50
        detail = f"got {r.get('span_name')!r} at {r.get('ratio')}×"
    return Result(name, bool(ok), detail)


def note_check(target: str) -> Result:
    p = note.problems(LAB / target / "root_cause.md")
    return Result("root-cause note: span, magnitude, next step", not p, "; ".join(p) or "complete")


def l8_check() -> Result:
    p = LAB / "runs" / "l8-export.json"
    name = "L.8: traces exported over OTLP/HTTP JSON"
    if not p.is_file():
        return Result(name, False, "run: python l8_export.py   (starts a local collector; no key needed)")
    r = json.loads(p.read_text())
    ok = r.get("format") == "l8-export/1" and r.get("ok") and (r.get("spans") or 0) >= 1
    where = r.get("endpoint", "")
    return Result(name, bool(ok), f"{where} status={r.get('status')} spans={r.get('spans')}"
                  + ("" if ok else " (export did not succeed; rerun l8_export.py)"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else "starter"
    print("d1 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [run_tests(LAB, target, name="tracer, instrumentation, diagnosis and export tests")]
    if a.ci:
        results.append(diagnose_check(target, holdout=True))
    else:
        results += [diagnose_check(target, holdout=False), diagnose_check(target, holdout=True),
                    note_check(target), l8_check()]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
