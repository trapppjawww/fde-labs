#!/usr/bin/env python3
"""Measure tool-call correctness: the bad 15-tool set vs your rewrite, same model, same tasks.

  python eval.py                              # dev tasks, bad vs yours (LAB_TARGET, starter by default)
  python eval.py --target solution            # the reference rewrite (recorded mode replays real runs, $0)
  python eval.py --tasks holdout              # the held-out suite the assessment grades
  python eval.py --sets yours --only d05,d09 --show
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py    # your tools on a local model, $0

Writes runs/a2-<target>-<tasks>-<model>.json.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import agent  # noqa: E402
import bad_tools  # noqa: E402
from labkit import LabError, describe_settings, load_settings  # noqa: E402
from labkit.target import load, target_name  # noqa: E402


def summarize(label: str, toolset, traces: list[dict], grades: list[tuple[bool, list[str]]]) -> dict:
    n = len(traces)
    calls = [c for t in traces for c in t["calls"]]
    errs = [c for c in calls if c["error"]]
    return {
        "tool_set": label,
        "tools": len(toolset.TOOLS),
        "tool_def_tokens": agent.tool_tokens(toolset.TOOLS),
        "success_pct": round(100 * sum(ok for ok, _ in grades) / n, 1),
        "calls_per_task": round(len(calls) / n, 2),
        "error_pct": round(100 * len(errs) / len(calls), 1) if calls else 0.0,
        "crashes": sum(c["error"] == "crash" for c in calls),
        "step_limit_hits": sum(t["stop"] == "step_limit" for t in traces),
        "input_tokens_per_task": round(sum(t["input_tokens"] for t in traces) / n),
        "tasks": [{"id": t["id"], "ok": ok, "why": why, "final": t["final"], "stop": t["stop"],
                   "calls": [{k: c[k] for k in ("name", "arguments", "error")} for c in t["calls"]],
                   "input_tokens": t["input_tokens"]} for t, (ok, why) in zip(traces, grades)],
    }


def run(target: str, task_set: str, sets: list[str], only: list[str] | None = None, show: bool = False,
        settings=None, quiet: bool = False) -> dict:
    s = settings or load_settings(LAB)
    fset = s.fixture_set or (agent.DEFAULT_FIXTURE_SET if s.provider == "recorded" else "")
    tasks = [t for t in agent.load_tasks(task_set) if not only or t["id"] in only]
    toolsets = {"bad": bad_tools, "yours": load(LAB, "tools", target=target)}
    rows = {}
    for key in sets:
        ts = toolsets[key]
        traces, grades, t0 = [], [], time.monotonic()
        for task in tasks:
            tr = agent.run_task(task, ts, settings=s, fixture_set=fset)
            g = agent.grade(task, tr)
            traces.append(tr)
            grades.append(g)
            if show:
                print(f"  [{key}] {task['id']} {'PASS' if g[0] else 'FAIL'} calls="
                      f"{[c['name'] + ('!' if c['error'] else '') for c in tr['calls']]} {'; '.join(g[1])}")
        rows[key] = summarize(key, ts, traces, grades)
        rows[key]["wall_s"] = round(time.monotonic() - t0, 1)
    model = s.model if s.provider != "recorded" else f"recorded:{fset}"
    report = {"format": "a2-eval/1", "target": target, "task_set": task_set, "provider": s.provider, "model": model,
              "n_tasks": len(tasks), "rows": rows}
    if not quiet:
        print_table(report)
    return report


def print_table(r: dict) -> None:
    print(f"\nA2 tool-call correctness  ({r['task_set']} tasks: {r['n_tasks']}, model: {r['model']}, target: {r['target']})\n")
    print(f"{'tool set':10} {'tools':>5} {'def tokens':>10} {'success':>8} {'calls/task':>10} {'errors':>7} "
          f"{'crashes':>7} {'in tok/task':>11}")
    for row in r["rows"].values():
        print(f"{row['tool_set']:10} {row['tools']:5} {row['tool_def_tokens']:10} {row['success_pct']:7.1f}% "
              f"{row['calls_per_task']:10.2f} {row['error_pct']:6.1f}% {row['crashes']:7} {row['input_tokens_per_task']:11}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--target", choices=["starter", "solution"], default=None)
    ap.add_argument("--tasks", choices=["dev", "holdout"], default="dev")
    ap.add_argument("--sets", default="bad,yours")
    ap.add_argument("--only", default="")
    ap.add_argument("--show", action="store_true")
    args = ap.parse_args()
    target = args.target or target_name()
    try:
        s = load_settings(LAB)
    except LabError as e:
        print(f"Config problem: {e}", file=sys.stderr)
        return 2
    print(f"a2 eval  ({describe_settings(s)})")
    try:
        report = run(target, args.tasks, [x for x in args.sets.split(",") if x],
                     [x for x in args.only.split(",") if x] or None, args.show, s)
    except LabError as e:
        print(f"\n{e}", file=sys.stderr)
        return 1
    (LAB / "runs").mkdir(exist_ok=True)
    slug = report["model"].replace("/", "_").replace(":", "-")
    out = LAB / "runs" / f"a2-{target}-{args.tasks}-{slug}.json"
    out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"\nwrote {out.relative_to(LAB)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
