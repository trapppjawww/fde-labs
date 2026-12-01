#!/usr/bin/env python3
"""Module L.7: run the A1 eval on two models (one local, one hosted) and write a comparison report.

  python compare.py --a ollama:qwen2.5:3b --b openrouter:<model>:free --patterns p1,p2 \\
      --decision "your one-paragraph call: which model for which pattern, and why"
  python compare.py --a recorded:qwen2.5-3b --b recorded:qwen2.5-0.5b --patterns p1,p2   # $0 demo (two local models)

A config is provider:model. For `recorded`, the model part is the fixture set.
Uses the reference patterns by default (--target solution), so you can compare models before
you finish your own. Writes runs/l7-report.json and runs/l7-report.md (the expected format).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import common  # noqa: E402
import eval as ev  # noqa: E402

LOCAL = {"ollama", "lmstudio"}
RECORDED_LOCAL = {"qwen2.5-3b", "qwen2.5-0.5b"}  # fixture sets in this lab were recorded on Ollama


def run_config(spec: str, target: str, keys: list[str], cases) -> dict:
    provider, _, model = spec.partition(":")
    env = {"LAB_PROVIDER": provider}
    if provider == "recorded":
        env["LAB_FIXTURE_SET"] = model
    else:
        env["LAB_MODEL"] = model
    old = {k: os.environ.get(k) for k in ("LAB_PROVIDER", "LAB_MODEL", "LAB_FIXTURE_SET")}
    os.environ.update(env)
    common._settings = None
    try:
        print(f"== {spec}")
        rows = ev.run(target, keys, cases)
    finally:
        for k, v in old.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        common._settings = None
    local = provider in LOCAL or (provider == "recorded" and model in RECORDED_LOCAL)
    slim = {k: {f: r[f] for f in ("pattern", "pass_pct", "calls_per_case", "tokens_per_case", "usd_per_1k_cases",
                                  "median_latency_s", "real_cost_usd")} for k, r in rows.items()}
    return {"spec": spec, "provider": provider, "model": model, "local": local, "rows": slim}


def markdown(report: dict) -> str:
    a, b = report["configs"]
    out = [f"# L.7 comparison ({report['date']})", "",
           f"- A: `{a['spec']}` ({'local' if a['local'] else 'hosted'})",
           f"- B: `{b['spec']}` ({'local' if b['local'] else 'hosted'})", "",
           "| pattern | A pass | B pass | A $/1k | B $/1k | A latency | B latency |", "|---|---|---|---|---|---|---|"]
    for k in a["rows"]:
        ra, rb = a["rows"][k], b["rows"][k]
        out.append(f"| {k} {ra['pattern']} | {ra['pass_pct']}% | {rb['pass_pct']}% | ${ra['usd_per_1k_cases']:.2f} | "
                   f"${rb['usd_per_1k_cases']:.2f} | {ra['median_latency_s']} s | {rb['median_latency_s']} s |")
    out += ["", "$/1k = what the tokens would cost on gpt-6-luna; local runs actually cost $0.", "",
            "## Decision", "", report.get("decision") or "_(add one with --decision)_"]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True)
    ap.add_argument("--b", required=True)
    ap.add_argument("--patterns", default="p1,p2")
    ap.add_argument("--cases", default="")
    ap.add_argument("--target", choices=["starter", "solution"], default="solution")
    ap.add_argument("--decision", default="")
    args = ap.parse_args()
    keys = [k for k in args.patterns.split(",") if k in ev.PATTERNS]
    cases = [c for c in args.cases.split(",") if c] or None
    report = {"format": "l7-report/1", "date": time.strftime("%Y-%m-%d"), "target": args.target,
              "configs": [run_config(args.a, args.target, keys, cases), run_config(args.b, args.target, keys, cases)],
              "decision": args.decision.strip()}
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "l7-report.json").write_text(json.dumps(report, indent=1) + "\n")
    md = markdown(report)
    (LAB / "runs" / "l7-report.md").write_text(md)
    print("\n" + md + "\nwrote runs/l7-report.json and runs/l7-report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
