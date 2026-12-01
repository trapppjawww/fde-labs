"""The tool loop and the grader. Same loop and prompt for every tool set, so only the tools differ.

  run_task(task, toolset)   -> trace (calls, errors, final answer, tokens, CRM writes)
  grade(task, trace)        -> (passed, [reasons])
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from crm import CRM, ToolError  # noqa: E402
from labkit import complete  # noqa: E402

SYSTEM = (
    "You are a CRM assistant for Acme Sales. Today is Monday, 2026-11-30. You are helping Sam Ortiz "
    "(Account Executive, user id u_1, sam.ortiz@acme-sales.example). Use the tools to look things up or make "
    "changes. Only change what the user asked for. When you are finished, reply with a short final answer "
    "that states the facts the user asked for."
)
MAX_STEPS = 8
MAX_TOKENS = 300
DEFAULT_FIXTURE_SET = "qwen2.5-3b"


def tool_tokens(tools: list[dict]) -> int:
    """Rough size of the tool definitions the model reads on EVERY call (chars / 4)."""
    return len(json.dumps(tools)) // 4


def run_task(task: dict, toolset, settings=None, fixture_set: str | None = None) -> dict:
    crm = CRM()
    messages = [{"role": "user", "content": task["request"]}]
    calls, tin, tout, final, stop = [], 0, 0, "", "answered"
    for step in range(MAX_STEPS):
        c = complete(messages, system=SYSTEM, max_tokens=MAX_TOKENS, temperature=0.0, tools=toolset.TOOLS,
                     settings=settings, lab_dir=LAB, fixture_set=fixture_set)
        tin += c.input_tokens
        tout += c.output_tokens
        if not c.tool_calls:
            final = c.text
            break
        messages.append(c.message)
        for tc in c.tool_calls:
            rec = {"step": step, "name": tc["name"], "arguments": tc["arguments"], "error": None}
            try:
                out = toolset.call(crm, tc["name"], tc["arguments"])
            except ToolError as e:
                out, rec["error"] = f"Error: {e}", "tool_error"
            except Exception as e:  # noqa: BLE001 - a crash in the tool is data, not a lab failure
                out, rec["error"] = f"Error: internal error ({type(e).__name__}).", "crash"
            rec["result_chars"] = len(out)
            calls.append(rec)
            messages.append({"role": "tool", "tool_call_id": tc["id"], "name": tc["name"], "content": out})
    else:
        stop = "step_limit"
    return {"id": task["id"], "final": final, "stop": stop, "calls": calls, "input_tokens": tin,
            "output_tokens": tout, "writes": crm.writes, "state": crm.data}


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).lower().replace("\u2011", "-"))


def grade(task: dict, trace: dict) -> tuple[bool, list[str]]:
    ans = _norm(trace["final"])
    ans_nocomma = ans.replace(",", "")
    st = trace["state"]
    fails = []
    for chk in task["checks"]:
        t = chk["type"]
        if t == "answer_contains":
            miss = [x for x in chk["all"] if x not in ans]
            if miss:
                fails.append(f"answer lacks {miss}")
        elif t == "answer_any":
            if not any(x in ans or x.replace(",", "") in ans_nocomma for x in chk["any"]):
                fails.append(f"answer lacks any of {chk['any']}")
        elif t == "no_writes":
            if trace["writes"]:
                fails.append(f"changed data on a read-only request ({len(trace['writes'])} writes)")
        elif t == "max_writes":
            if len(trace["writes"]) > chk["n"]:
                fails.append(f"{len(trace['writes'])} writes (expected at most {chk['n']})")
        elif t == "field":
            rec = next((r for tbl in ("deals", "contacts", "companies") for r in st[tbl] if r["id"] == chk["id"]), None)
            if rec is None or rec.get(chk["field"]) != chk["equals"]:
                fails.append(f"{chk['id']}.{chk['field']} = {rec and rec.get(chk['field'])!r}, want {chk['equals']!r}")
        elif t == "note":
            if not any(n["about_id"] == chk["about_id"] and chk["contains"] in n["text"].lower() for n in st["notes"][4:]):
                fails.append(f"no new note on {chk['about_id']} containing '{chk['contains']}'")
        elif t == "task":
            new = st["tasks"][2:]
            ok = [x for x in new if x["assignee"] == chk["assignee"] and x["due_date"] == chk["due_date"]
                  and x.get("related_id") in chk["related_any"]]
            if not ok:
                got = [(x["assignee"], x["due_date"], x.get("related_id")) for x in new]
                fails.append(f"no task for {chk['assignee']} due {chk['due_date']} (got {got})")
        else:
            fails.append(f"unknown check {t}")
    return (not fails), fails


def load_tasks(name: str) -> list[dict]:
    path = LAB / "data" / f"tasks_{name}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
