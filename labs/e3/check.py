#!/usr/bin/env python3
"""e3 harness.

  python check.py        # grade YOUR adapter, write-up and the sealed holdout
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
from change_control import drift, snapshot  # noqa: E402
from compare import problems as result_problems  # noqa: E402
from fictional import scan_tree  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import target_name  # noqa: E402


def _run(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    before = snapshot(LAB)
    proc = subprocess.run(
        [sys.executable, str(LAB / "run.py"), "--target", target, "--set", dataset,
         "--mode", "airgap", "--out", str(dest), "--dashboard", str(dashboard)],
        cwd=LAB, capture_output=True, text=True,
    )
    after = snapshot(LAB)
    summary: dict = {}
    if dest.is_file():
        try:
            summary = json.loads(dest.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            summary = {}
    summary["_exit"] = proc.returncode
    summary["_stderr"] = (proc.stderr or "")[-400:]
    summary["_drift"] = drift(before, after)
    return summary


def _match(name: str, summary: dict, expected_path: Path) -> list[Result]:
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    if not summary.get("results"):
        return [Result(name, False, f"pipeline produced no results: {summary.get('_stderr') or 'empty'}")]
    issues = result_problems(summary, expected)
    n_ok = sum(1 for r in summary.get("results") or [] if r.get("ok"))
    n = len(summary.get("results") or [])
    return [
        Result(
            f"{name}: air-gapped results match the gold",
            not issues,
            "; ".join(issues[:4]) or f"{n_ok}/{n} tasks ok",
        )
    ]


def exam(target: str) -> list[Result]:
    tmp = LAB / "runs"
    tmp.mkdir(exist_ok=True)
    out: list[Result] = []

    practice = _run(target, "practice", tmp / "practice.json", tmp / "report.html")
    holdout = _run(target, "holdout", tmp / "holdout.json", tmp / "holdout.html")
    out.extend(_match("practice", practice, LAB / "data" / "practice" / "expected.json"))
    out.extend(_match("sealed holdout", holdout, LAB / "data" / "holdout" / "expected.json"))

    for label, path in (("practice write-up", tmp / "report.html"), ("holdout write-up", tmp / "holdout.html")):
        probs = review.problems(path)
        out.append(Result(f"trade-off write-up ({label})", not probs, "; ".join(probs) or "complete"))

    for label, root in (("practice set", LAB / "data" / "practice"),
                        ("holdout set", LAB / "data" / "holdout")):
        issues = scan_tree(root)
        out.append(Result(
            f"fictional data only ({label})",
            not issues,
            "; ".join(issues[:3]) or "reserved .example emails, FICTIONAL DATA notice",
        ))

    for label, summary in (("practice", practice), ("holdout", holdout)):
        drift_issues = summary.get("_drift") or []
        out.append(Result(
            f"change control held ({label})",
            not drift_issues,
            "; ".join(drift_issues[:3]) or "cloud/, runtime/ and data/ unchanged",
        ))
        blocked = [e for e in (summary.get("network_log") or []) if e.get("blocked")]
        # A correct run should never need a blocked host. Starter will show blocked hosted names.
        public = [e for e in blocked if str(e.get("host") or "") not in {"127.0.0.1", "::1"}]
        # Don't fail a correct solution if the log is empty; fail if results already failed.
        # We only add an informational/strict check: no successful call to a public host.
        allowed_bad = [e for e in (summary.get("network_log") or []) if not e.get("blocked") and str(e.get("host")) not in {"127.0.0.1", "::1"}]
        out.append(Result(
            f"air-gap held ({label})",
            not allowed_bad,
            "; ".join(str(e.get("host")) for e in allowed_bad[:3]) or (f"{len(public)} blocked public attempts, loopback only" if public or not allowed_bad else "loopback only"),
        ))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args(argv)
    target = "solution" if args.ci else target_name()
    print("e3 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="air-gap, legacy map, change control and report tests"),
    ] + exam(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
