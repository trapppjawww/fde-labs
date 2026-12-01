#!/usr/bin/env python3
"""b3 harness.

  python check.py        # grade YOUR policy, write-up and the sealed holdout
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
from compare import problems as result_problems  # noqa: E402
from fictional import scan_tree  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import target_name  # noqa: E402


def _run(target: str, dataset: str, dest: Path, dashboard: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, str(LAB / "run.py"), "--target", target, "--set", dataset,
         "--out", str(dest), "--dashboard", str(dashboard)],
        cwd=LAB, capture_output=True, text=True,
    )
    summary: dict = {}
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
    if not summary.get("target"):
        return [Result(name, False, f"pipeline produced no results: {summary.get('_stderr') or 'empty'}")]
    issues = result_problems(summary, expected)
    t, u, n = summary["target"], summary.get("uncompacted") or {}, summary.get("naive") or {}
    detail = (
        "; ".join(issues[:4])
        or (
            f"after {t['passed']}/{t['total']} hit {t['turn_hit_rate']:.3f}; "
            f"before {u.get('passed', 0)}/{u.get('total', 0)} hit {u.get('turn_hit_rate', 0):.3f}; "
            f"naive {n.get('passed', 0)}/{n.get('total', 0)} hit {n.get('turn_hit_rate', 0):.3f}"
        )
    )
    return [Result(
        f"{name}: compaction keeps cache hits, matches gold, beats naive and the uncompacted long task",
        not issues,
        detail,
    )]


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
        out.append(Result(f"metrics write-up ({label})", not probs, "; ".join(probs) or "complete"))
    for label, root in (("practice pack", LAB / "data" / "practice"), ("holdout pack", LAB / "data" / "holdout")):
        issues = scan_tree(root)
        out.append(Result(
            f"fictional data only ({label})",
            not issues,
            "; ".join(issues[:4]) or "reserved domains and notice present",
        ))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args(argv)
    target = "solution" if args.ci else target_name()
    print("b3 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="prefix, compaction, skills, sub-agent and write-up tests"),
    ] + exam(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
