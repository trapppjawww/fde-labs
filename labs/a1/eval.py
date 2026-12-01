#!/usr/bin/env python3
"""Run the patterns on the 18 return cases and print the comparison table.

  python eval.py                         # all patterns, LAB_TARGET (starter by default), current provider
  python eval.py --target solution       # the reference patterns (recorded mode replays real runs, $0)
  python eval.py --patterns p1,p7 --cases c01,c14 --show
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py   # your patterns on a local model, $0

Writes runs/a1-<target>-<label>.json. Cost column = what the same tokens would cost on gpt-6-luna.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import common  # noqa: E402
from labkit.target import load  # noqa: E402
from policy_engine import decide  # noqa: E402

PATTERNS = {
    "p1": ("p1_augmented", "augmented LLM (baseline)"),
    "p2": ("p2_chain", "prompt chaining"),
    "p3": ("p3_route", "routing"),
    "p4": ("p4_parallel", "parallelization (3 votes)"),
    "p5": ("p5_orchestrator", "orchestrator-workers"),
    "p6": ("p6_evaluator", "evaluator-optimizer"),
    "p7": ("p7_agent", "autonomous agent"),
}


def correct(answer, gold) -> bool:
    return (isinstance(answer, dict) and answer.get("eligible") == gold["eligible"]
            and abs(float(answer.get("refund_usd", -1)) - gold["refund_usd"]) <= 0.01)


def hybrid_solver(p2):
    """Bonus row: the chain's LLM extraction, then the policy as plain code."""
    def solve(question):
        got = p2.extract(question)
        if got is None:
            return None
        oid, facts = got
        return decide(common.ORDERS[oid], {f["item"]: f["condition"] for f in facts})
    return solve


def run(target: str, keys: list[str], case_ids: list[str] | None, show: bool = False, quiet: bool = False) -> dict:
    cases = [c for c in common.load_cases() if not case_ids or c["id"] in case_ids]
    rows = {}
    solvers = {k: (load(LAB, PATTERNS[k][0], target=target).solve, PATTERNS[k][1]) for k in keys}
    if "p2" in keys:
        solvers["p2+code"] = (hybrid_solver(load(LAB, "p2_chain", target=target)), "chain step 1 + policy as code (bonus)")
    for key, (solve, label) in solvers.items():
        results, t0 = [], time.monotonic()
        for c in cases:
            answer, st = common.measure(solve, c["question"])
            ok = correct(answer, c["gold"])
            results.append({"id": c["id"], "ok": ok, "answer": answer, "gold": c["gold"], **st.__dict__})
            if show:
                print(f"  {key} {c['id']} {'PASS' if ok else 'FAIL'} got={answer} gold={c['gold']}")
        n = len(results)
        rows[key] = {
            "pattern": label,
            "pass_pct": round(100 * sum(r["ok"] for r in results) / n, 1),
            "calls_per_case": round(sum(r["calls"] for r in results) / n, 2),
            "tokens_per_case": round(sum(r["input_tokens"] + r["output_tokens"] for r in results) / n),
            "usd_per_1k_cases": round(1000 * sum(r["cost_usd"] for r in results) / n, 3),
            "median_latency_s": round(statistics.median(r["latency_ms"] for r in results) / 1000, 2),
            "real_cost_usd": round(sum(r["real_cost_usd"] for r in results), 6),
            "wall_s": round(time.monotonic() - t0, 1),
            "cases": results,
        }
        if not quiet:
            print(f"  {key:8} done: {rows[key]['pass_pct']}% pass", flush=True)
    return rows


def table(rows: dict) -> str:
    out = ["| pattern | pass | calls/case | tokens/case | $ per 1k cases (gpt-6-luna) | median latency |",
           "|---|---|---|---|---|---|"]
    for key, r in rows.items():
        out.append(f"| {key} {r['pattern']} | {r['pass_pct']}% | {r['calls_per_case']} | {r['tokens_per_case']} | "
                   f"${r['usd_per_1k_cases']:.2f} | {r['median_latency_s']} s |")
    return "\n".join(out)


def label() -> str:
    s = common.settings()
    if s.provider == "recorded":
        return f"recorded-{s.fixture_set}"
    return f"{s.provider}-{(s.model or 'default').replace('/', '_').replace(':', '-')}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=["starter", "solution"], default=os.environ.get("LAB_TARGET", "starter"))
    ap.add_argument("--patterns", default=",".join(PATTERNS))
    ap.add_argument("--cases", default="")
    ap.add_argument("--show", action="store_true", help="print every case")
    args = ap.parse_args()
    keys = [k.strip() for k in args.patterns.split(",") if k.strip() in PATTERNS]
    print(f"a1 eval: target={args.target} model={label()} patterns={','.join(keys)}")
    rows = run(args.target, keys, [c for c in args.cases.split(",") if c] or None, args.show)
    md = table(rows)
    print("\n" + md + "\n\nLatency in recorded mode = the original live latency on the recording machine (CPU).")
    out = LAB / "runs" / f"a1-{args.target}-{label()}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"target": args.target, "model": label(), "date": time.strftime("%Y-%m-%d"),
                               "table_md": md, "rows": rows}, indent=1) + "\n")
    print(f"wrote {out.relative_to(LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
