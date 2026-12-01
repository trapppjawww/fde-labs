#!/usr/bin/env python3
"""d4 harness.

  python check.py        # grade YOUR pipeline + report, and the sealed holdout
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
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402


def _bench(target: str, tasks: Path, dest: Path) -> dict:
    proc = subprocess.run(
        [sys.executable, str(LAB / "bench.py"), "--target", target,
         "--tasks", str(tasks), "--dashboard", str(dest)],
        cwd=LAB, capture_output=True, text=True,
    )
    sidecar = dest.with_suffix(".json")
    summary = {}
    if sidecar.is_file():
        try:
            summary = json.loads(sidecar.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            summary = {}
    summary["_exit"] = proc.returncode
    summary["_stderr"] = (proc.stderr or "")[-400:]
    return summary


def _alarm(target: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(LAB / "alarm_drill.py"), "--target", target, "--max-steps", "4"],
        cwd=LAB, capture_output=True, text=True,
    )
    return {"exit": proc.returncode, "out": (proc.stdout or "") + (proc.stderr or "")}


def exam(target: str) -> list[Result]:
    out: list[Result] = []
    tmp = LAB / "runs"
    tmp.mkdir(exist_ok=True)

    practice = _bench(target, LAB / "data" / "tasks.json", tmp / "report.html")
    holdout = _bench(target, LAB / "data" / "holdout.json", tmp / "holdout.html")

    def cut_and_quality(name: str, summary: dict) -> list[Result]:
        if not summary.get("before"):
            return [Result(name, False, f"bench failed: {summary.get('_stderr') or 'no summary'}")]
        cut = float(summary.get("cost_cut") or 0)
        b, a = summary["before"]["score"], summary["after"]["score"]
        rows = [
            Result(
                f"{name}: cost cut at least 50%",
                cut + 1e-12 >= 0.5,
                f"cut={100*cut:.1f}%  ${summary['before']['cost_usd']:.6f} → ${summary['after']['cost_usd']:.6f} (pricing.json)",
            ),
            Result(
                f"{name}: no eval drop",
                a["pass_rate"] >= b["pass_rate"],
                f"{b['passes']}/{b['n']} → {a['passes']}/{a['n']}",
            ),
        ]
        return rows

    out.extend(cut_and_quality("practice (24)", practice))
    out.extend(cut_and_quality("sealed holdout (12)", holdout))

    # Latency: after should be faster on this box because of cache hits + parallel tools.
    if practice.get("before"):
        # Starter noise is a few milliseconds; the reference path saves several
        # 80ms tool waits (cache hits + parallel). Require a real gap.
        saved = practice["before"]["latency_ms"] - practice["after"]["latency_ms"]
        faster = saved >= 200
        out.append(Result(
            "practice wall time improved by at least 200 ms (measured on this box)",
            faster,
            f"{practice['before']['latency_ms']:.0f} → {practice['after']['latency_ms']:.0f} ms (saved {saved:.0f} ms); {practice.get('latency_note')}",
        ))
        note = practice.get("latency_note") or practice.get("after", {}).get("latency_note") or ""
        out.append(Result(
            "latency is labeled as measured on this box",
            "measured on this box" in note.lower(),
            note or "missing latency_note",
        ))

    for label, path in (("practice report", tmp / "report.html"), ("holdout report", tmp / "holdout.html")):
        probs = review.problems(path)
        out.append(Result(f"stakeholder report ({label})", not probs, "; ".join(probs) or "complete"))

    alarm = _alarm(target)
    out.append(Result(
        "runaway loop trips the request budget at 4 steps",
        alarm["exit"] == 0,
        alarm["out"][-200:] or f"exit {alarm['exit']}",
    ))
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args(argv)
    from labkit.target import target_name
    target = "solution" if args.ci else target_name()
    print("d4 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [
        run_tests(LAB, target, name="accounting, cascade, cache, budget and report tests"),
    ] + exam(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
