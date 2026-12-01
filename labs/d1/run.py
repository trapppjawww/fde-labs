#!/usr/bin/env python3
"""Run the support agent, write traces, optionally plant a named bug.

  python run.py --target solution                  # recorded model, $0, writes runs/traces.json
  python run.py --target solution --bug slow_order # plant the practice regression
  python run.py --show                             # print the answer and a span tree
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import agent  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import load, target_name  # noqa: E402
from otel import Tracer  # noqa: E402


def span_tree(trace: dict) -> str:
    by_parent: dict[str | None, list] = {}
    for s in trace["spans"]:
        by_parent.setdefault(s.get("parent_span_id"), []).append(s)
    lines = []

    def walk(pid, indent):
        for s in by_parent.get(pid, []):
            err = " ERROR" if s.get("status") == "ERROR" else ""
            lines.append(f"{'  ' * indent}{s['name']}  {s['duration_ms']:.1f}ms{err}")
            walk(s["span_id"], indent + 1)

    walk(None, 0)
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None)
    ap.add_argument("--bug", default=None, choices=list(__import__("store").BUGS))
    ap.add_argument("--task", default=None, help="task id (default: all of data/tasks_dev.jsonl)")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    target = a.target or target_name()
    inst_mod = load(LAB, "instrument", target=target)
    settings = load_settings(LAB)
    fset = settings.fixture_set or (agent.DEFAULT_FIXTURE_SET if settings.provider == "recorded" else "")
    tracer = Tracer()
    inst = inst_mod.Instrument(tracer)
    tasks = [t for t in agent.load_tasks("dev") if not a.task or t["id"] == a.task]
    if not tasks:
        print("no tasks matched")
        return 2
    for t in tasks:
        result = agent.run_task(t["request"], inst, settings=settings, fixture_set=fset, bug=a.bug,
                                conversation_id=t["id"])
        print(f"{t['id']}: {result['answer'][:160].replace(chr(10), ' ')}")
        if a.show and tracer.traces():
            print(span_tree(tracer.traces()[-1]))
            print()
    (LAB / "runs").mkdir(exist_ok=True)
    out = LAB / "runs" / "traces.json"
    tracer.export_json(out)
    print(f"\nwrote {out}  ({len(tracer.traces())} traces, {len(tracer.spans)} spans)"
          + (f", bug={a.bug}" if a.bug else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
