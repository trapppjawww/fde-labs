#!/usr/bin/env python3
"""e2 harness.

  python check.py        # grade YOUR pipeline, report and the sealed holdout
  python check.py --ci   # CI: setup + the reference against the same checks, $0
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import review  # noqa: E402
from compare import problems as table_problems  # noqa: E402
from solution.validate import load_contract, validate as official_validate  # noqa: E402
from fictional import scan_tree  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402


def _run(target: str, dump: Path, dest: Path, dashboard: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, str(LAB / "run.py"), "--target", target,
         "--dump", str(dump), "--out", str(dest), "--dashboard", str(dashboard)],
        cwd=LAB, capture_output=True, text=True,
    )
    summary = {}
    if dest.is_file():
        try:
            summary = json.loads(dest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            summary = {}
    summary["_exit"] = proc.returncode
    summary["_stderr"] = (proc.stderr or "")[-400:]
    return summary


def _match(name: str, summary: dict, expected_path: Path) -> list[Result]:
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    if not summary.get("customers") and not summary.get("orders"):
        return [Result(name, False, f"pipeline produced no tables: {summary.get('_stderr') or 'empty'}")]
    issues = table_problems(summary, expected)
    official = official_validate(summary, load_contract())
    return [
        Result(
            f"{name}: cleaned tables match the gold",
            not issues,
            "; ".join(issues[:4]) or f"{summary['counts']['customers']} customers, {summary['counts']['orders']} orders, {summary['counts']['invoices']} invoices",
        ),
        Result(
            f"{name}: data contract holds",
            not official,
            f"{len(official)} official violation(s)" + (f"; learner said holds={summary.get('contract_holds')}" if official else ""),
        ),
    ]


def exam(target: str) -> list[Result]:
    tmp = LAB / "runs"
    tmp.mkdir(exist_ok=True)
    out: list[Result] = []

    practice = _run(target, LAB / "data" / "practice" / "dump", tmp / "clean.json", tmp / "report.html")
    holdout = _run(target, LAB / "data" / "holdout" / "dump", tmp / "holdout.json", tmp / "holdout.html")
    out.extend(_match("practice", practice, LAB / "data" / "practice" / "expected.json"))
    out.extend(_match("sealed holdout", holdout, LAB / "data" / "holdout" / "expected.json"))

    for label, path in (("practice report", tmp / "report.html"), ("holdout report", tmp / "holdout.html")):
        probs = review.problems(path)
        out.append(Result(f"data-quality report ({label})", not probs, "; ".join(probs) or "complete"))

    for label, root in (("practice dump", LAB / "data" / "practice" / "dump"),
                        ("holdout dump", LAB / "data" / "holdout" / "dump")):
        issues = scan_tree(root)
        out.append(Result(f"fictional data only ({label})", not issues, "; ".join(issues[:3]) or "reserved .example emails, 555 phones, FICTIONAL DATA notice"))

    # Clean output must also stay fictional
    for label, summary in (("practice output", practice), ("holdout output", holdout)):
        emails = [c.get("email", "") for c in summary.get("customers") or []]
        bad = [e for e in emails if e and not e.lower().endswith((".example", ".test"))]
        out.append(Result(
            f"cleaned {label} uses reserved email domains",
            not bad,
            ", ".join(bad) or "all .example/.test",
        ))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args(argv)
    from labkit.target import target_name
    target = "solution" if args.ci else target_name()
    print("e2 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="discovery, ETL, contract and report tests"),
    ] + exam(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
