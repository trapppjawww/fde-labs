#!/usr/bin/env python3
"""Step 5: hand your connector to a model. Sync first, then ask questions the agent answers with two tools.

  python agent.py                 # recorded (qwen2.5:3b replies), $0, uses YOUR connector + sync
  python agent.py --target solution --show
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python agent.py --show     # live, local, $0

Each task runs in a fresh mock world: run the sync, add the task's faults, then let the model ask.
Recordings key on the exact messages, including tool results, so a connector that returns
different data than the reference falls off the recording (run it live or locally instead).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

import agent_tools  # noqa: E402
from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import load  # noqa: E402
from mocks.grade import clients  # noqa: E402
from mocks.server import MockWorld  # noqa: E402

SYSTEM = ("You are a support-operations assistant. Use the tools to look up helpdesk escalations and CRM cases. "
          "Answer with the facts the user asked for (ids, case numbers, priorities). If a tool says data is "
          "unavailable, say so plainly and don't guess.")
MAX_STEPS = 6
MAX_TOKENS = 300
DEFAULT_FIXTURE_SET = "qwen2.5-3b"


def load_tasks() -> list[dict]:
    return [json.loads(x) for x in (LAB / "data" / "agent_tasks.jsonl").read_text().splitlines() if x.strip()]


def run_task(task: dict, target: str, settings=None, fixture_set: str | None = None) -> dict:
    conn, syn = load(LAB, "connector", target=target), load(LAB, "sync", target=target)
    with MockWorld([]) as w:
        hd, crm = clients(w, conn)
        syn.sync_escalations(hd, crm)
        w.plan.extend(task.get("faults", []))
        hd, crm = clients(w, conn)
        messages = [{"role": "user", "content": task["request"]}]
        calls, final, stop = [], "", "answered"
        for _ in range(MAX_STEPS):
            c = complete(messages, system=SYSTEM, max_tokens=MAX_TOKENS, temperature=0.0, tools=agent_tools.TOOLS,
                         settings=settings, lab_dir=LAB, fixture_set=fixture_set)
            if not c.tool_calls:
                final = c.text
                break
            messages.append(c.message)
            for tc in c.tool_calls:
                try:
                    out = agent_tools.call(hd, crm, conn.ApiError, tc["name"], tc["arguments"] or {})
                except Exception as e:  # noqa: BLE001 - a crash in a tool is data
                    out = f"Error: internal error ({type(e).__name__})."
                calls.append({"name": tc["name"], "arguments": tc["arguments"], "error": out.startswith("Error")})
                messages.append({"role": "tool", "tool_call_id": tc["id"], "name": tc["name"], "content": out})
        else:
            stop = "step_limit"
        return {"id": task["id"], "final": final, "calls": calls, "stop": stop}


def grade(task: dict, trace: dict) -> tuple[bool, list[str]]:
    ans = re.sub(r"\s+", " ", trace["final"].lower())
    fails = []
    for chk in task["checks"]:
        if chk["type"] == "all" and (miss := [x for x in chk["values"] if x.lower() not in ans]):
            fails.append(f"answer lacks {miss}")
        if chk["type"] == "any" and not any(x.lower() in ans for x in chk["values"]):
            fails.append(f"answer lacks any of {chk['values']}")
        if chk["type"] == "none" and (bad := [x for x in chk["values"] if x.lower() in ans]):
            fails.append(f"answer states {bad}, which it couldn't know")
    return not fails, fails


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default=None, help="starter (default) or solution")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    from labkit.target import target_name
    target = a.target or target_name()
    s = load_settings(LAB)
    fset = s.fixture_set or (DEFAULT_FIXTURE_SET if s.provider == "recorded" else "")
    rows = []
    for task in load_tasks():
        tr = run_task(task, target, settings=s, fixture_set=fset)
        ok, why = grade(task, tr)
        rows.append({"id": task["id"], "ok": ok, "why": why, "final": tr["final"], "calls": tr["calls"]})
        print(f"{task['id']} {'PASS' if ok else 'FAIL'}  calls={[c['name'] + ('!' if c['error'] else '') for c in tr['calls']]}"
              + (f"  {'; '.join(why)}" if why else ""))
        if a.show:
            print("   ", tr["final"].replace("\n", " ")[:300])
    n = sum(r["ok"] for r in rows)
    model = s.model if s.provider != "recorded" else f"recorded:{fset}"
    print(f"\n{n}/{len(rows)} answered correctly ({model}, target {target})")
    (LAB / "runs").mkdir(exist_ok=True)
    tag = re.sub(r"[^a-zA-Z0-9.]+", "-", model)
    (LAB / "runs" / f"e1-agent-{target}-{tag}.json").write_text(json.dumps(
        {"format": "e1-agent/1", "target": target, "provider": s.provider, "model": model, "rows": rows}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
