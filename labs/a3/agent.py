#!/usr/bin/env python3
"""Recorded agent: a model uses the chat host's read tools against the local MCP server.

  python agent.py --target solution
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \\
      python agent.py --target solution
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from client import ChatHost  # noqa: E402
from crm import Crm  # noqa: E402
from labkit import complete  # noqa: E402
from labkit.config import load_settings  # noqa: E402
from labkit.target import load  # noqa: E402
from protocol import READ_TOOLS  # noqa: E402
from transport import Demo  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_TOKENS = 160
MAX_STEPS = 4
SYSTEM = (
    "You are a CRM assistant. Use the tools to look up accounts and contacts. "
    "Answer with the exact names, emails and tiers from the tool results. Do not guess."
)
TOOLS = [
    {"name": "crm_search_accounts", "description": "Search CRM accounts by name, id, owner, tier or region.",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
    {"name": "crm_get_contact", "description": "Look up one contact by id, name or email.",
     "parameters": {"type": "object", "properties": {"contact": {"type": "string"}}, "required": ["contact"]}},
]


def load_tasks() -> list[dict]:
    return [json.loads(x) for x in (LAB / "data" / "agent_tasks.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]


def _approve(tool: dict, _args: dict) -> bool:
    return tool.get("name") in READ_TOOLS


def run_task(task: dict, host: ChatHost, *, settings=None, fixture_set: str | None = None) -> dict:
    messages = [{"role": "user", "content": task["question"]}]
    final, calls = "", []
    for _ in range(MAX_STEPS):
        c = complete(
            messages, system=SYSTEM, max_tokens=MAX_TOKENS, temperature=0.0, tools=TOOLS,
            settings=settings, lab_dir=LAB, fixture_set=fixture_set or DEFAULT_FIXTURE_SET,
        )
        if not c.tool_calls:
            final = c.text or ""
            break
        messages.append(c.message)
        for tc in c.tool_calls:
            out = host.call(tc["name"], tc.get("arguments") or {})
            if out.get("blocked"):
                text = f"Error: host blocked {tc['name']}."
            else:
                result = out.get("result") or {}
                items = result.get("content") or []
                text = items[0]["text"] if items and isinstance(items[0], dict) else json.dumps(out)
            calls.append({"name": tc["name"], "arguments": tc.get("arguments")})
            messages.append({"role": "tool", "tool_call_id": tc["id"], "name": tc["name"], "content": text})
    ok = all(x.lower() in (final or "").lower() for x in task["expect"])
    return {"id": task["id"], "final": final, "ok": ok, "expect": task["expect"], "calls": calls}


def run_all(target: str, *, settings=None, fixture_set: str | None = None) -> list[dict]:
    Server = load(LAB, "server", target=target).Server
    policy = load(LAB, "policy", target=target)
    crm = Crm()
    demo = Demo(Server(crm))
    try:
        host = ChatHost(demo.base, policy, approver=_approve)
        host.login()
        return [run_task(t, host, settings=settings, fixture_set=fixture_set) for t in load_tasks()]
    finally:
        demo.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="starter")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    rows = run_all(a.target, settings=load_settings())
    for r in rows:
        print(("OK" if r["ok"] else "FAIL"), r["id"], (r["final"] or "")[:200].replace("\n", " ") if a.show or not r["ok"] else "")
    print(f"{sum(r['ok'] for r in rows)}/{len(rows)} recorded CRM answers")
    (LAB / "runs").mkdir(exist_ok=True)
    (LAB / "runs" / "agent.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    return 0 if all(r["ok"] for r in rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
