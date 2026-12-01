#!/usr/bin/env python3
"""a2 harness.

  python check.py        # grade YOUR tool set: contract tests, tool review, held-out score, L.5 container run
  python check.py --ci   # CI: setup + reference contract + recorded held-out reference, $0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import review  # noqa: E402
from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402
from labkit.target import load  # noqa: E402


def review_check(target: str) -> Result:
    tools = load(LAB, "tools", target=target)
    probs = review.problems(LAB / target / "tool_review.md", [t["name"] for t in tools.TOOLS])
    return Result("tool review: all 15 bad tools accounted for", not probs,
                  "; ".join(probs[:3]) + (f" (+{len(probs) - 3} more)" if len(probs) > 3 else "") or "complete")


def holdout_check() -> Result:
    name = "held-out suite: your tools beat the bar"
    runs = sorted((p for p in (LAB / "runs").glob("a2-starter-holdout-*.json") if "recorded" not in p.name),
                  key=lambda p: p.stat().st_mtime)
    runs = [json.loads(p.read_text()) for p in runs]
    runs = [r for r in runs if {"bad", "yours"} <= set(r["rows"]) and r["n_tasks"] == 12]
    if not runs:
        return Result(name, False, "run: LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py --tasks holdout"
                                   "   (or any live provider)")
    r = runs[-1]
    bad, yours = r["rows"]["bad"]["success_pct"], r["rows"]["yours"]["success_pct"]
    ok = yours >= review.THRESHOLD_PCT and yours - bad >= review.MARGIN_PTS and r["rows"]["yours"]["crashes"] == 0
    return Result(name, ok, f"{r['model']}: yours {yours}% vs bad {bad}% (need >= {review.THRESHOLD_PCT:.0f}% "
                            f"and +{review.MARGIN_PTS:.0f} points, no crashes)")


def l5_check() -> Result:
    p = LAB / "runs" / "l5-container.json"
    name = "L.5: harness passes in a rebuilt devcontainer"
    if not p.is_file():
        return Result(name, False, "rebuild the container (see README, L.5), then inside it: python l5_container.py")
    r = json.loads(p.read_text())
    ok = r.get("format") == "l5-container/1" and r.get("harness_ok") and all(r.get("checks", {}).values())
    where = "Codespaces" if r.get("codespaces") else "local devcontainer"
    return Result(name, bool(ok), f"{where}, {r.get('checked_at')}" + ("" if ok else " (some checks failed; rerun it)"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args()
    target = "solution" if args.ci else "starter"
    print("a2 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [run_tests(LAB, target, name="tool contract + loop tests"), review_check(target)]
    if not args.ci:
        results += [holdout_check(), l5_check()]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
