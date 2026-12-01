"""Run uncompacted, naive, and target policies on a task pack."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .loop import HarnessResult, run_harness
from .stub import StubModel
from .tools import ToolHost
from .workspace import Workspace


def run_bundle(target_factory, pack: Path, dest: Path, naive_factory, uncompacted_factory) -> dict:
    tasks = json.loads((pack / "tasks.json").read_text(encoding="utf-8"))
    dest.mkdir(parents=True, exist_ok=True)
    rows = {
        "uncompacted": _run_policy(uncompacted_factory, pack, dest / "uncompacted", tasks),
        "naive": _run_policy(naive_factory, pack, dest / "naive", tasks),
        "target": _run_policy(target_factory, pack, dest / "target", tasks),
    }
    return {
        "set": pack.name,
        "notice": "FICTIONAL DATA. Invented for the B3 lab. No real personal data.",
        "uncompacted": _summarize(rows["uncompacted"]),
        "naive": _summarize(rows["naive"]),
        "target": _summarize(rows["target"]),
    }


def _run_policy(factory, pack: Path, dest: Path, tasks: list[dict]) -> list[dict]:
    out = []
    for task in tasks:
        work = dest / task["id"]
        if work.exists():
            shutil.rmtree(work)
        shutil.copytree(pack / "repo", work)
        policy = factory(work)
        host = ToolHost(Workspace(work), subagent=lambda goal, t=task: _sub_summary(t, goal))
        result = run_harness(
            task["prompt"],
            host,
            StubModel(task),
            policy,
            max_turns=int(task.get("max_turns") or 16),
            budget_tokens=int(task.get("budget_tokens") or 2500),
            compact_threshold=int(task.get("compact_threshold") or 900),
        )
        out.append(grade_task(result, task))
    return out


def _sub_summary(task: dict, goal: str) -> str:
    # Sub-agent returns only a short summary; the noisy body never enters the parent.
    return str(task.get("subagent_summary") or f"summary: {goal}")


def grade_task(result: HarnessResult, task: dict) -> dict:
    expect = task.get("expect") or {}
    reasons: list[str] = []
    answer = result.answer or ""
    if expect.get("equals"):
        wanted = str(expect["equals"]).strip()
        if wanted.lower() not in answer.lower():
            reasons.append(f"answer {answer!r} != {wanted!r}")
    for phrase in expect.get("must_contain") or []:
        if str(phrase).lower() not in answer.lower():
            reasons.append(f"answer missing {phrase!r}")
    if expect.get("stop") and result.stop != expect["stop"]:
        reasons.append(f"stop {result.stop!r} != {expect['stop']!r}")
    elif expect.get("equals") and result.stop != "final":
        reasons.append(f"expected a final stop, got {result.stop!r}")
    cache = result.cache or {}
    min_hit = expect.get("min_turn_hit_rate")
    if min_hit is not None and cache.get("turn_hit_rate", 0) + 1e-9 < float(min_hit):
        reasons.append(f"turn hit rate {cache.get('turn_hit_rate')} < {min_hit}")
    return {
        "id": task["id"],
        "ok": not reasons,
        "reasons": reasons,
        "answer": answer,
        "stop": result.stop,
        "turns": result.turns,
        "tokens": result.tokens,
        "error": result.error,
        "cache": cache,
    }


def _summarize(rows: list[dict]) -> dict:
    passed = sum(1 for r in rows if r["ok"])
    tokens = sum(int(r.get("tokens") or 0) for r in rows)
    turns = sum(int(r.get("turns") or 0) for r in rows)
    # Aggregate cache across tasks (token-weighted).
    prompt = sum(int((r.get("cache") or {}).get("prompt_tokens") or 0) for r in rows)
    cached = sum(int((r.get("cache") or {}).get("cached_tokens") or 0) for r in rows)
    hits = sum(int((r.get("cache") or {}).get("hits") or 0) for r in rows)
    eligible = sum(max(int((r.get("cache") or {}).get("turns") or 0) - 1, 0) for r in rows)
    return {
        "passed": passed,
        "total": len(rows),
        "tokens": tokens,
        "turns": turns,
        "turn_hit_rate": (hits / eligible) if eligible else 0.0,
        "token_hit_rate": (cached / prompt) if prompt else 0.0,
        "cached_tokens": cached,
        "prompt_tokens": prompt,
        "tasks": rows,
    }
