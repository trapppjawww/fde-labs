#!/usr/bin/env python3
"""c5 harness.

  python check.py        # grade YOUR gate, config, dashboard + the sealed exam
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
from labkit.target import load  # noqa: E402


def _run_ci(config: str, target: str, dashboard: Path) -> tuple[int, dict]:
    dash = dashboard
    proc = subprocess.run(
        [sys.executable, str(LAB / "run_ci.py"), "--config", config, "--target", target,
         "--dashboard", str(dash), "--baseline", str(LAB / "data" / "baseline.json")],
        cwd=LAB, capture_output=True, text=True,
    )
    summary = {}
    path = LAB / "runs" / "ci.json"
    if path.is_file():
        try:
            summary = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            summary = {}
    return proc.returncode, summary


def exam(target: str) -> list[Result]:
    out: list[Result] = []
    tmp = LAB / "runs"
    tmp.mkdir(exist_ok=True)
    cases = [
        ("experiments/regress.json", True, "sealed regressing PR is blocked"),
        ("experiments/improve.json", False, "sealed improved PR is allowed"),
        ("experiments/holdout-bad.json", True, "sealed holdout regression is blocked"),
        ("experiments/small.json", True, "n=8 is blocked as too small to ship"),
    ]
    for config, must_block, name in cases:
        dash = tmp / ("exam-" + Path(config).stem + ".html")
        code, summary = _run_ci(config, target, dash)
        blocked = code != 0 or bool((summary.get("decision") or {}).get("block"))
        ok = blocked is must_block
        detail = f"exit {code}, decision={summary.get('decision')}"
        out.append(Result(name, ok, "ok" if ok else detail))
        # dashboard review on the two headline PRs
        if "regress" in config or "improve" in config:
            probs = review.problems(dash) if dash.is_file() else ["missing dashboard"]
            out.append(Result(f"stakeholder dashboard ({Path(config).stem})", not probs, "; ".join(probs) or "complete"))
    return out


def template_check() -> Result:
    yml = LAB / "templates" / "eval-gate.yml"
    if not yml.is_file():
        return Result("workflow template lives in templates/", False, "missing templates/eval-gate.yml")
    if (LAB / ".github" / "workflows").exists():
        return Result("no .github/workflows in this lab", False, "remove it; install only into YOUR repo")
    text = yml.read_text(encoding="utf-8")
    missing = []
    if "LAB_PROVIDER: recorded" not in text and "LAB_PROVIDER:recorded" not in text:
        missing.append("must default to recorded mode")
    if "python run_ci.py" not in text:
        missing.append("must run python run_ci.py (the local/graded command)")
    if ".github/workflows" in text and "trapppjawww" in text:
        pass  # comments may mention the course remotes
    return Result("workflow template is in templates/ and stays off origin", not missing, "; ".join(missing) or "recorded, run_ci.py, not under .github/")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ci", action="store_true")
    a = ap.parse_args()
    target = "solution" if a.ci else "starter"
    print("c5 harness" + (" (CI mode)" if a.ci else ""))
    results = setup_checks(LAB) + [
        template_check(),
        run_tests(LAB, target, name="gate, config, CI runner and dashboard tests"),
    ] + exam(target)
    ok = print_results(results)
    print("\nAll required checks pass." if ok else "\nSome checks failed; see FAIL lines above.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
