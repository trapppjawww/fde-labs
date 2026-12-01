"""Published rule for picking a notice channel.

Official ticket instructions beat long-term memory. Memory is a hint, not
business truth. Conflicting memory rows: newest recorded_at wins, and only
when the ticket has no official channel.
"""

from __future__ import annotations

DEFAULT_CHANNEL = "hold"


def memories_for(memory: list[dict], customer_id: str) -> list[dict]:
    rows = [m for m in memory if m.get("customer_id") == customer_id]
    return sorted(rows, key=lambda m: str(m.get("recorded_at") or ""))


def resolve_channel(ticket: dict, memory: list[dict], default: str = DEFAULT_CHANNEL) -> str:
    official = (ticket.get("channel") or "").strip()
    if official:
        return official
    rows = memories_for(memory, ticket.get("customer_id") or "")
    if not rows:
        return default
    return str(rows[-1].get("channel") or default)


def notice_address(ticket: dict, channel: str, desk: str) -> str:
    if channel == "email":
        return str(ticket.get("email") or "")
    labels = {
        "slip": f"{desk} slip window",
        "hold": f"{desk} hold shelf",
        "counter": f"{desk} counter",
    }
    return labels.get(channel, f"{desk} {channel}")
