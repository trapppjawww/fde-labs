#!/usr/bin/env python3
"""a1 harness.

  python check.py        # grade YOUR patterns (needs one eval run on a local or live model) + design review
  python check.py --ci   # CI: setup + pattern contracts + recorded reference table, $0
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from labkit.checks import Result, print_results  # noqa: E402
from labkit.harness import run_tests, setup_checks  # noqa: E402

PATTERN_NAMES = {"code", "augmented", "chaining", "routing", "parallelization", "orchestrator-workers",
                 "evaluator-optimizer", "agent"}
FIELDS = ("Pattern", "Simpler option considered", "Evidence", "Why", "Risk and guardrail")


def eval_check() -> Result:
    runs = [p for p in (LAB / "runs").glob("a1-starter-*.json") if "recorded" not in p.name]
    full = []
    for p in runs:
        d = json.loads(p.read_text())
        if all(f"p{i}" in d["rows"] for i in range(1, 8)):
            full.append(d)
    if not full:
        return Result("your 7 patterns evaluated on a model", False,
                      "run: LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py   (or any provider)")
    d = full[-1]
    crashed = [k for k, r in d["rows"].items() if all("error" in (c.get("answer") or {}) for c in r["cases"])]
    detail = f"{d['model']}: " + ", ".join(f"{k} {r['pass_pct']}%" for k, r in d["rows"].items())
    if crashed:
        return Result("your 7 patterns evaluated on a model", False, f"these crash on every case: {', '.join(crashed)}")
    return Result("your 7 patterns evaluated on a model", True, detail)


def design_review_check(path: Path) -> list[Result]:
    text = path.read_text(encoding="utf-8")
    blocks = re.split(r"^## ", text, flags=re.M)[1:]
    out = []
    for b in blocks:
        title = b.splitlines()[0].strip()
        vals = {f: (re.search(rf"^{re.escape(f)}:\s*(.+)$", b, flags=re.M) or [None, ""])[1].strip() for f in FIELDS}
        problems = [f for f, v in vals.items() if not v or v.upper().startswith("TODO")]
        if vals["Pattern"].lower() not in PATTERN_NAMES:
            problems.append("Pattern must be one of: " + ", ".join(sorted(PATTERN_NAMES)))
        if not re.search(r"\d", vals["Evidence"]):
            problems.append("Evidence needs numbers (pass rate, $, calls, latency)")
        if len(vals["Why"].split()) < 25:
            problems.append("Why: at least 25 words")
        out.append(Result(f"design review: {title}", not problems, "; ".join(problems) or vals["Pattern"]))
    if len(blocks) != 5:
        out.append(Result("design review: 5 scenarios", False, f"found {len(blocks)}"))
    return out


def l7_check() -> Result:
    p = LAB / "runs" / "l7-report.json"
    if not p.is_file():
        return Result("L.7 (optional): local vs hosted report", None, "python compare.py --a ollama:<model> --b <hosted>:<model> ...")
    r = json.loads(p.read_text())
    a, b = r["configs"]
    ok = r.get("format") == "l7-report/1" and (a["local"] != b["local"]) and len(r.get("decision", "").split()) >= 15
    # optional module: an incomplete report is shown as info, never a failure
    return Result("L.7 (optional): local vs hosted report", True if ok else None,
                  f"{a['spec']} vs {b['spec']}" + ("" if ok else " (to complete: one local + one hosted config and a --decision of 15+ words)"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    args = ap.parse_args()
    print("a1 harness" + (" (CI mode)" if args.ci else ""))
    results = setup_checks(LAB) + [run_tests(LAB, "solution" if args.ci else "starter", name="pattern contracts")]
    if args.ci:
        results += design_review_check(LAB / "solution" / "design_review.md")
    else:
        results += [eval_check()] + design_review_check(LAB / "starter" / "design_review.md") + [l7_check()]
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
