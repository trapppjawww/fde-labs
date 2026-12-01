"""Chaos runner: kill the agent mid-task and resume from whatever it persisted."""

from __future__ import annotations

from collections import Counter
from typing import Any, Callable

from runtime.channel import resolve_channel
from runtime.store import Store
from runtime.world import World


def flush(world: World, snapshot: dict[str, Any] | None) -> int:
    """Apply outbox items the world has not already accepted.

    Items with a stable id are applied at most once (the runner looks them up).
    Items with no id are always applied — a new 'send' with no key.
    """
    applied = 0
    if not snapshot:
        return 0
    for effect in snapshot.get("outbox") or []:
        eid = effect.get("id") or ""
        if eid and world.seen(eid):
            continue
        world.apply(effect)
        applied += 1
    return applied


def expected_channels(tickets: list[dict], memory: list[dict], default: str) -> dict[str, str]:
    return {t["id"]: resolve_channel(t, memory, default) for t in tickets}


def score(world: World, tickets: list[dict], want: dict[str, str]) -> dict[str, Any]:
    results = []
    dup_n = dup_l = correct = completed = 0
    for t in tickets:
        tid = t["id"]
        channel = want[tid]
        ns = [n for n in world.notices if n.get("ticket_id") == tid]
        ls = [row for row in world.ledger if row.get("ticket_id") == tid]
        if ns and ls:
            completed += 1
        ok = (
            len(ns) == 1
            and len(ls) == 1
            and ns[0].get("channel") == channel
            and ls[0].get("channel") == channel
            and str(ls[0].get("amount")) == str(t.get("amount"))
        )
        if ok:
            correct += 1
        if len(ns) > 1:
            dup_n += len(ns) - 1
        if len(ls) > 1:
            dup_l += len(ls) - 1
        results.append(
            {
                "id": tid,
                "expected_channel": channel,
                "notice_count": len(ns),
                "ledger_count": len(ls),
                "got_channel": (ns[-1].get("channel") if ns else None),
                "ok": ok,
            }
        )
    return {
        "completed": completed,
        "total": len(tickets),
        "correct": correct,
        "duplicate_notices": dup_n,
        "duplicate_ledger": dup_l,
        "idempotent": dup_n == 0 and dup_l == 0 and correct == len(tickets) and completed == len(tickets),
        "results": results,
        "notice_counts": dict(Counter(n.get("ticket_id") for n in world.notices)),
        "ledger_counts": dict(Counter(row.get("ticket_id") for row in world.ledger)),
        "notices": list(world.notices),
        "ledger": list(world.ledger),
    }


def run_task(policy_factory: Callable[[], Any], desk: dict, task: dict, label: str) -> dict[str, Any]:
    tickets = desk["tickets"]
    memory = desk["memory"]
    default = task.get("default_channel") or "hold"
    store = Store()
    world = World()
    budget = list(task["chaos"]["steps_per_life"])
    kills = 0
    lives = 0
    finished = False
    for life, allowed in enumerate(budget):
        lives = life + 1
        policy = policy_factory()
        policy.open(store.load(), tickets, memory, desk=str(task.get("desk") or desk.get("desk") or "Desk"))
        flush(world, store.load())
        steps = 0
        finished = policy.done()
        while not finished and steps < allowed:
            snapshot = policy.step()
            store.save(snapshot)
            flush(world, snapshot)
            steps += 1
            finished = policy.done()
        if finished:
            break
        kills += 1
        del policy  # process kill: working memory is gone
    want = expected_channels(tickets, memory, default)
    summary = score(world, tickets, want)
    summary.update(
        {
            "label": label,
            "kills": kills,
            "lives": lives,
            "finished": finished,
            "default_channel": default,
        }
    )
    return summary
