#!/usr/bin/env python3
"""Run the naive baseline against your pipeline and write a before-and-after report.

  python bench.py                  # starter vs baseline, practice set
  python bench.py --target solution
  python bench.py --tasks data/holdout.json --dashboard runs/holdout.html

Costs come from pricing.json. Wall times are measured on this box.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from accounting import CHEAP, EXPENSIVE, load_catalog, load_tasks  # noqa: E402
from baseline import Baseline  # noqa: E402
from eval_score import score  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from tools import LATENCY_NOTE  # noqa: E402


def _pipeline(target: str, catalog: dict):
    mod = load(LAB, "pipeline", target)
    return mod.Pipeline(catalog)


def _report(target: str):
    return load(LAB, "report", target)


def run_pipe(pipe, tasks: list[dict]) -> list[dict]:
    turns = []
    for task in tasks:
        turn = pipe.handle(task["question"])
        turns.append(turn.as_dict() if hasattr(turn, "as_dict") else dict(turn))
    return turns


def summarize(name: str, turns: list[dict], tasks: list[dict]) -> dict:
    sc = score(turns, tasks)
    cost = sum(float(t.get("cost_usd") or 0) for t in turns)
    latency = sum(float(t.get("latency_ms") or 0) for t in turns)
    cache_hits = sum(1 for t in turns if t.get("cache_hit"))
    cheap = sum(1 for t in turns for c in (t.get("calls") or []) if c.get("model") == CHEAP)
    expensive = sum(1 for t in turns for c in (t.get("calls") or []) if c.get("model") == EXPENSIVE)
    return {
        "name": name,
        "score": {k: sc[k] for k in ("n", "passes", "pass_rate")},
        "cost_usd": round(cost, 8),
        "latency_ms": round(latency, 3),
        "latency_note": LATENCY_NOTE,
        "cache_hits": cache_hits,
        "cheap_calls": cheap,
        "expensive_calls": expensive,
        "rows": sc["rows"],
        "turns": turns,
    }


def compare(before: dict, after: dict) -> dict:
    b, a = before["cost_usd"], after["cost_usd"]
    cut = ((b - a) / b) if b else 0.0
    quality_ok = after["score"]["pass_rate"] >= before["score"]["pass_rate"]
    ok = cut + 1e-12 >= 0.5 and quality_ok
    return {
        "cost_cut": cut,
        "quality_ok": quality_ok,
        "ok": ok,
        "decision": "SHIP" if ok else "DO NOT SHIP",
    }


def run(target: str, task_file: str, dest: Path) -> dict:
    catalog = load_catalog()
    tasks = load_tasks(Path(task_file).name if Path(task_file).parent.name == "data" else Path(task_file).name)
    # allow a path under data/ or a basename
    if Path(task_file).is_file():
        tasks = json.loads(Path(task_file).read_text(encoding="utf-8"))["tasks"]
    else:
        tasks = load_tasks(task_file)

    pricing = json.loads((LAB / "pricing.json").read_text(encoding="utf-8"))
    before = summarize("baseline", run_pipe(Baseline(catalog), tasks), tasks)
    after = summarize("engineered", run_pipe(_pipeline(target, catalog), tasks), tasks)
    cmp = compare(before, after)
    summary = {
        "target": target,
        "task_file": Path(task_file).name,
        "pricing_updated": pricing.get("_updated", "2026-12-01"),
        "pricing_source": "pricing.json (Research, USD per 1M tokens, standard on-demand, checked 2026-12-01)",
        "cheap_model": CHEAP,
        "expensive_model": EXPENSIVE,
        "latency_note": LATENCY_NOTE,
        "before": {k: v for k, v in before.items() if k != "turns"},
        "after": {k: v for k, v in after.items() if k != "turns"},
        **cmp,
        # keep turns only in the json sidecar, not the HTML input
        "_turns": {"before": before["turns"], "after": after["turns"]},
    }
    dest.parent.mkdir(parents=True, exist_ok=True)
    # report renderer should not need the raw turns
    public = {k: v for k, v in summary.items() if k != "_turns"}
    _report(target).render(public, dest)
    sidecar = dest.with_suffix(".json")
    sidecar.write_text(json.dumps(public, indent=2) + "\n", encoding="utf-8")
    # full dump for debugging / the agent
    (LAB / "runs" / "bench-full.json").write_text(
        json.dumps({**public, "turns": summary["_turns"]}, indent=2) + "\n", encoding="utf-8"
    )
    return public


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--target", default=target_name())
    p.add_argument("--tasks", default=str(LAB / "data" / "tasks.json"))
    p.add_argument("--dashboard", default=str(LAB / "runs" / "report.html"))
    args = p.parse_args(argv)
    summary = run(args.target, args.tasks, Path(args.dashboard))
    print(
        f"{summary['decision']}: cost cut {100*summary['cost_cut']:.1f}% "
        f"({summary['before']['cost_usd']:.6f} → {summary['after']['cost_usd']:.6f} USD, pricing.json) "
        f"pass {summary['before']['score']['passes']}/{summary['before']['score']['n']} → "
        f"{summary['after']['score']['passes']}/{summary['after']['score']['n']} "
        f"wall {summary['before']['latency_ms']:.0f} → {summary['after']['latency_ms']:.0f} ms "
        f"({LATENCY_NOTE})"
    )
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
