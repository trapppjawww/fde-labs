#!/usr/bin/env python3
"""c3 harness.

  python eval.py && python check.py     # grade YOUR evaluators + judge (recorded, $0)
  python check.py --ci                  # setup + tests + the reference evaluators, $0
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
from labkit.target import target_name  # noqa: E402

# Held-out (test) thresholds. Align on dev; these numbers are what you report.
MIN_CODE_ACC = 0.95
MIN_JUDGE_RECALL = 0.70
MIN_JUDGE_KAPPA = 0.40  # blocks a constant-NO judge, which otherwise has recall 1.0


def _metrics(target: str) -> dict | None:
    p = LAB / target / "eval.json"
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def code_check(report: dict | None, name: str) -> Result:
    title = f"code evaluator {name} on held-out test"
    if not report or "test" not in (report.get("metrics") or {}):
        return Result(title, False, "run: python eval.py   (writes starter/eval.json or solution/eval.json)")
    m = report["metrics"]["test"][name]
    ok = m["accuracy"] >= MIN_CODE_ACC
    detail = (f"accuracy={m['accuracy']} (need ≥{MIN_CODE_ACC}); "
              f"fail-class recall={m['recall_fail']} kappa={m['kappa']}  "
              f"tp/tn/fp/fn={m['tp']}/{m['tn']}/{m['fp']}/{m['fn']}")
    return Result(title, ok, detail)


def judge_check(report: dict | None) -> Result:
    title = "faithful LLM judge on held-out test"
    if not report or "test" not in (report.get("metrics") or {}):
        return Result(title, False, "run: python eval.py")
    m = report["metrics"]["test"]["faithful"]
    ok = m["recall_fail"] >= MIN_JUDGE_RECALL and m["kappa"] >= MIN_JUDGE_KAPPA
    detail = (f"fail-class recall={m['recall_fail']} (need ≥{MIN_JUDGE_RECALL}), "
              f"kappa={m['kappa']} (need ≥{MIN_JUDGE_KAPPA}), "
              f"precision_fail={m['precision_fail']} accuracy={m['accuracy']}  "
              f"tp/tn/fp/fn={m['tp']}/{m['tn']}/{m['fp']}/{m['fn']}")
    return Result(title, ok, detail)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else target_name()
    print("c3 harness" + (" (CI mode)" if a.ci else ""))
    if a.ci or target == "solution":
        # rebuild eval.json from recordings so CI does not depend on a stale file
        import eval as ev
        report = ev.run(target, progress=False)
        (LAB / target / "eval.json").write_text(json.dumps(report, indent=1) + "\n")
    else:
        report = _metrics(target)
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="evaluator, metrics and recorded-judge tests"),
    ]
    for name in ev_names():
        results.append(code_check(report, name))
    results.append(judge_check(report))
    ok = print_results(results)
    if ok:
        print("\nAll required checks pass.")
    else:
        print("\nSome checks failed; see FAIL lines above.")
        print("Implement starter/evaluators.py and starter/judge.py, then: python eval.py && python check.py")
        print("Align the judge prompt on the dev split; the harness scores the held-out test split only.")
    return 0 if ok else 1


def ev_names():
    return ("no_pii", "required_tool", "no_ignored_error", "write_consistent", "policy_window")


if __name__ == "__main__":
    raise SystemExit(main())
