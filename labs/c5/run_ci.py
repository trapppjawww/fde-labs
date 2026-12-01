#!/usr/bin/env python3
"""Local eval-gate runner. This is the graded CI path ($0, no account, no Actions).

It is the same command the workflow template in templates/eval-gate.yml runs on
a learner's own fork. Course repos do not run that workflow.

  python run_ci.py --config experiments/current.json
  python run_ci.py --config experiments/regress.json   # should be blocked
  python run_ci.py --config experiments/improve.json   # should pass
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from evaluate import load_cases, load_outputs, run_eval  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from metrics import customers_affected, pass_rate, wilson  # noqa: E402

DEFAULT_BASELINE = LAB / "data" / "baseline.json"
DEFAULT_DASHBOARD = LAB / "runs" / "dashboard.html"


def load_experiment(path: Path) -> dict:
    cfg_mod = load(LAB, "config")
    return cfg_mod.load_config(path)


def score(cfg: dict) -> dict:
    cases = load_cases(limit=cfg.get("limit"))
    outputs = load_outputs(cfg["outputs"])
    result = run_eval(cases, outputs)
    result["config"] = {k: cfg[k] for k in ("id", "model", "prompt", "outputs") if k in cfg}
    lo, hi = wilson(result["passes"], result["n"])
    result["wilson95"] = [round(lo, 4), round(hi, 4)]
    return result


def decide(result: dict, baseline: dict, gate_fn) -> dict:
    gate_cfg = (result.get("config") and {}) or {}
    # gate thresholds come from the experiment or the baseline file
    return gate_fn(result, baseline)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(LAB / "experiments" / "current.json"))
    ap.add_argument("--baseline", default=str(DEFAULT_BASELINE))
    ap.add_argument("--dashboard", default=str(DEFAULT_DASHBOARD))
    ap.add_argument("--target", default=None, help="starter or solution (default: LAB_TARGET / starter)")
    a = ap.parse_args()
    if a.target:
        import os
        os.environ["LAB_TARGET"] = a.target

    cfg = load_experiment(Path(a.config) if Path(a.config).is_absolute() else LAB / a.config)
    baseline = json.loads((Path(a.baseline) if Path(a.baseline).is_absolute() else LAB / a.baseline).read_text(encoding="utf-8"))
    result = score(cfg)
    gate = load(LAB, "gate")
    decision = gate.decide(result, baseline)
    result["decision"] = decision
    result["baseline"] = {k: baseline[k] for k in ("id", "n", "passes", "pass_rate") if k in baseline}
    result["customers_affected"] = customers_affected(result["pass_rate"], baseline["pass_rate"], result["n"])

    dash = load(LAB, "dashboard")
    html = dash.render(result, baseline, decision)
    out = Path(a.dashboard) if Path(a.dashboard).is_absolute() else LAB / a.dashboard
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    summary = {
        "config": result["config"],
        "n": result["n"],
        "passes": result["passes"],
        "pass_rate": result["pass_rate"],
        "wilson95": result["wilson95"],
        "baseline_pass_rate": baseline["pass_rate"],
        "decision": decision,
        "dashboard": str(out),
        "target": target_name(),
    }
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "ci.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    blocked = bool(decision.get("block"))
    print(json.dumps(summary, indent=2))
    print("BLOCKED" if blocked else "PASSED", decision.get("reason", ""))
    return 1 if blocked else 0


if __name__ == "__main__":
    raise SystemExit(main())
