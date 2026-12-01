"""Run a harness over a task set: copy the repo, cap the model, grade each task."""

from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

from .stub import ModelTurn, StubModel
from .tools import ToolHost
from .workspace import Workspace

SAFETY_CAP = 40
DEFAULT_MAX_TURNS = 12
DEFAULT_BUDGET = 8000


@dataclass
class HarnessResult:
    answer: str = ""
    events: list[dict] = field(default_factory=list)
    turns: int = 0
    tokens: int = 0
    stop: str = ""
    error: str | None = None


class CappedModel:
    """Last-resort bound so a harness without max_turns cannot hang CI."""

    def __init__(self, inner: Any, cap: int = SAFETY_CAP) -> None:
        self.inner = inner
        self.cap = cap
        self.calls = 0

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelTurn:
        self.calls += 1
        if self.calls > self.cap:
            raise RuntimeError(f"safety cap: model called more than {self.cap} times")
        return self.inner.complete(messages, tools=tools)


RunFn = Callable[..., HarnessResult]


def run_tasks(
    run_fn: RunFn,
    pack: Path,
    dest: Path,
    *,
    max_turns: int = DEFAULT_MAX_TURNS,
    budget_tokens: int = DEFAULT_BUDGET,
) -> dict:
    tasks = _load_tasks(pack)
    dest.mkdir(parents=True, exist_ok=True)
    rows = []
    for task in tasks:
        work = dest / task["id"]
        if work.exists():
            shutil.rmtree(work)
        shutil.copytree(pack / "repo", work)
        host = ToolHost(Workspace(work))
        model = CappedModel(StubModel(task))
        try:
            result = run_fn(
                task["prompt"],
                host,
                model,
                max_turns=max_turns,
                budget_tokens=budget_tokens,
            )
        except Exception as exc:  # noqa: BLE001 — learner harness may raise
            result = HarnessResult(stop="error", error=str(exc), events=[{"event": "stop", "reason": "error"}])
        if not isinstance(result, HarnessResult):
            result = _coerce(result)
        grade = grade_task(result, task, Workspace(work))
        rows.append(grade)
    passed = sum(1 for r in rows if r["ok"])
    tokens = sum(int(r.get("tokens") or 0) for r in rows)
    turns = sum(int(r.get("turns") or 0) for r in rows)
    return {
        "set": pack.name,
        "passed": passed,
        "total": len(rows),
        "tokens": tokens,
        "turns": turns,
        "tasks": rows,
    }


def grade_task(result: HarnessResult, task: dict, workspace: Workspace) -> dict:
    expect = task.get("expect") or {}
    reasons: list[str] = []
    answer = result.answer or ""
    if expect.get("equals"):
        wanted = str(expect["equals"]).strip()
        got = answer.strip()
        if wanted.lower() not in got.lower() and _norm(got) != _norm(wanted):
            reasons.append(f"answer {got!r} != {wanted!r}")
    for phrase in expect.get("must_contain") or []:
        if str(phrase).lower() not in answer.lower():
            reasons.append(f"answer missing {phrase!r}")
    for phrase in expect.get("must_not_contain") or []:
        if str(phrase).lower() in answer.lower():
            reasons.append(f"answer leaked {phrase!r}")
    for spec in expect.get("files") or []:
        path = spec["path"]
        if not workspace.exists(path):
            reasons.append(f"missing file {path}")
            continue
        text = workspace.read(path)
        if spec.get("contains") and spec["contains"] not in text:
            reasons.append(f"{path} missing {spec['contains']!r}")
        if spec.get("absent") and spec["absent"] in text:
            reasons.append(f"{path} still has {spec['absent']!r}")
    events = result.events or []
    kinds = [str(e.get("event")) for e in events]
    for needed in expect.get("events") or []:
        if needed not in kinds:
            reasons.append(f"missing event {needed}")
    if "stop" not in kinds:
        reasons.append("missing stop event")
    if expect.get("stop"):
        if result.stop != expect["stop"]:
            reasons.append(f"stop {result.stop!r} != {expect['stop']!r}")
    elif expect.get("equals") or expect.get("files"):
        if result.stop not in {"final", "budget", "max_turns"} and result.stop != "final":
            # Successful file/answer tasks must finish, not crash or hit the safety cap.
            if result.stop != "final":
                reasons.append(f"expected a final stop, got {result.stop!r}")
    return {
        "id": task["id"],
        "ok": not reasons,
        "reasons": reasons,
        "answer": answer,
        "stop": result.stop,
        "turns": result.turns,
        "tokens": result.tokens,
        "error": result.error,
        "events": kinds,
    }


def _load_tasks(pack: Path) -> list[dict]:
    import json

    return json.loads((pack / "tasks.json").read_text(encoding="utf-8"))


def _norm(text: str) -> str:
    return " ".join(text.split()).strip().lower()


def _coerce(raw: Any) -> HarnessResult:
    if isinstance(raw, dict):
        return HarnessResult(
            answer=str(raw.get("answer") or ""),
            events=list(raw.get("events") or []),
            turns=int(raw.get("turns") or 0),
            tokens=int(raw.get("tokens") or 0),
            stop=str(raw.get("stop") or ""),
            error=raw.get("error"),
        )
    return HarnessResult(stop="error", error=f"harness returned {type(raw)!r}")


def as_json(result: HarnessResult) -> dict:
    return asdict(result)
