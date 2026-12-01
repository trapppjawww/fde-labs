#!/usr/bin/env python3
"""a6 harness.

  python check.py        # grade YOUR memory policy, write-up and the sealed holdout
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
    if not summary.get("durable"):
        return [Result(name, False, f"pipeline produced no results: {summary.get('_stderr') or 'empty'}")]
    issues = result_problems(summary, expected)
    d = summary["durable"]
    n = summary.get("naive") or {}
    detail = (
        "; ".join(issues[:4])
        or (
            f"{d['correct']}/{d['total']} correct, {d['duplicate_notices']} dupe notices, "
            f"{'idempotent' if d['idempotent'] else 'NOT idempotent'} "
            f"(naive {n.get('correct', 0)}/{n.get('total', 0)}, {n.get('duplicate_notices', '?')} dupes)"
        )
    )
    return [Result(f"{name}: durable policy finishes the chaos test without duplicate side effects", not issues, detail)]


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
        out.append(Result(f"comparison write-up ({label})", not probs, "; ".join(probs) or "complete"))
    for label, root in (("practice desk", LAB / "data" / "practice"),
                        ("holdout desk", LAB / "data" / "holdout")):
        issues = scan_tree(root)
        out.append(Result(
            f"fictional data only ({label})",
            not issues,
            "; ".join(issues[:3]) or "reserved .example emails, FICTIONAL DATA notice",
        ))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args(argv)
    target = "solution" if args.ci else target_name()
    print("a6 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="memory, checkpoint, chaos and report tests"),
    ] + exam(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
