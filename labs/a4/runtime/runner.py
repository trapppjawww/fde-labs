"""Run one long-horizon task under a fixed lab-token budget."""

from __future__ import annotations

import json
from pathlib import Path

from tokens import count_messages, count_tokens

from .archive import Archive
from .stub import StubModel

MAX_STEPS = 24  # 6 checkpoints * (search + read + answer) with a little headroom


def _format_search(hits: list[dict]) -> str:
    if not hits:
        return "SEARCH RESULTS: none"
    lines = ["SEARCH RESULTS (teasers only; read a document to see its body):"]
    for hit in hits:
        lines.append(f"- [{hit['id']}] {hit['title']}: {hit['teaser']}")
    return "\n".join(lines)


def _format_read(payload: dict) -> str:
    if payload.get("error"):
        return f"READ ERROR: {payload['error']}"
    return f"READ [{payload['id']}] {payload['title']}\nBODY:\n{payload['body']}"


def _normalize(text: str) -> str:
    return " ".join((text or "").strip().lower().split())


def grade_answer(got: str, want: str) -> bool:
    return _normalize(got) == _normalize(want) or _normalize(want) in _normalize(got)


def run_task(policy, archive_path: Path, task: dict, *, label: str = "") -> dict:
    archive = Archive(archive_path)
    model = StubModel()
    if hasattr(policy, "bind"):
        policy.bind(archive)
    budget = int(task["token_budget"])
    history: list[dict] = []
    notes = ""
    used = 0
    steps = 0
    log: list[dict] = []
    results: list[dict] = []
    stopped = None

    for cp in task["checkpoints"]:
        # The policy sees the new question as an observation.
        observation = f"CHECKPOINT {cp['id']}: {cp['question']}"
        history, notes = policy.observe(history, notes, observation)
        answered = False
        last_text = ""
        for _ in range(8):
            if steps >= MAX_STEPS:
                stopped = "step limit"
                break
            messages = policy.prepare(
                history=history,
                notes=notes,
                budget=budget,
                used=used,
                brief=task.get("brief") or "",
            )
            prompt_tokens = count_messages(messages)
            if used + prompt_tokens + 8 > budget:
                stopped = "token budget"
                break
            steps += 1
            action = model.complete(messages, checkpoint=cp)
            if action["type"] == "answer":
                last_text = action["text"]
                out_tokens = count_tokens(last_text)
                used += prompt_tokens + out_tokens
                history, notes = policy.after(history, notes, action, observation=last_text)
                log.append({"checkpoint": cp["id"], "action": "answer", "text": last_text, "prompt_tokens": prompt_tokens, "output_tokens": out_tokens})
                answered = True
                break
            if action["type"] == "tool" and action["name"] == "search":
                hits = archive.search(action["args"]["query"])
                text = _format_search(hits)
                out_tokens = count_tokens(text)
                used += prompt_tokens + out_tokens
                history, notes = policy.after(history, notes, action, observation=text)
                log.append({"checkpoint": cp["id"], "action": "search", "query": action["args"]["query"], "hits": [h["id"] for h in hits], "prompt_tokens": prompt_tokens, "output_tokens": out_tokens})
                continue
            if action["type"] == "tool" and action["name"] == "read":
                payload = archive.read(action["args"]["doc_id"])
                text = _format_read(payload)
                out_tokens = count_tokens(text)
                used += prompt_tokens + out_tokens
                history, notes = policy.after(history, notes, action, observation=text)
                log.append({"checkpoint": cp["id"], "action": "read", "doc_id": action["args"]["doc_id"], "prompt_tokens": prompt_tokens, "output_tokens": out_tokens})
                continue
            stopped = "unknown action"
            break
        ok = answered and grade_answer(last_text, cp["answer"])
        results.append({
            "id": cp["id"],
            "question": cp["question"],
            "expected": cp["answer"],
            "got": last_text if answered else "",
            "ok": ok,
            "stopped": None if answered else (stopped or "no answer"),
        })
        if stopped:
            break

    if stopped:
        done = {r["id"] for r in results}
        for cp in task["checkpoints"]:
            if cp["id"] not in done:
                results.append({
                    "id": cp["id"],
                    "question": cp["question"],
                    "expected": cp["answer"],
                    "got": "",
                    "ok": False,
                    "stopped": stopped,
                })

    ok_n = sum(1 for r in results if r["ok"])
    return {
        "notice": task.get("notice") or "FICTIONAL DATA. Invented for the A4 lab. No real personal data.",
        "label": label or getattr(policy, "name", "policy"),
        "task": task.get("id"),
        "token_budget": budget,
        "tokens_used": used,
        "under_budget": used <= budget and stopped != "token budget",
        "steps": steps,
        "successes": ok_n,
        "total": len(task["checkpoints"]),
        "success_rate": ok_n / len(task["checkpoints"]) if task["checkpoints"] else 0.0,
        "stopped": stopped,
        "results": results,
        "notes": notes,
        "log": log,
    }
