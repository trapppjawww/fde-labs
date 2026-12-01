"""Naive policy: everything lives in working memory. Restarts replay side effects."""

from __future__ import annotations

from typing import Any

NAME = "naive"


class Policy:
    name = NAME

    def __init__(self) -> None:
        self.tickets: list[dict] = []
        self.memory: list[dict] = []
        self.index = 0
        self.phase = 0
        self.outbox: list[dict] = []
        self.business: dict[str, Any] = {"tickets": {}, "ledger": []}

    def launch(self, tickets: list[dict], memory: list[dict]) -> None:
        self.open(None, tickets, memory)

    def resume(self, snapshot: dict | None, tickets: list[dict], memory: list[dict]) -> None:
        # Naive resume ignores the snapshot — working memory starts empty.
        self.open(None, tickets, memory)

    def pause(self) -> dict:
        return {}

    def open(self, snapshot: dict | None, tickets: list[dict], memory: list[dict], desk: str = "Desk") -> None:
        _ = snapshot, desk
        self.tickets = tickets
        self.memory = memory
        self.index = 0
        self.phase = 0
        self.outbox = []
        self.business = {"tickets": {}, "ledger": []}

    def done(self) -> bool:
        return self.index >= len(self.tickets)

    def _channel(self, ticket: dict) -> str:
        # Treat long-term memory as truth. Official ticket instructions lose.
        # Conflicting rows: the first one wins, not the newest.
        for row in self.memory:
            if row.get("customer_id") == ticket.get("customer_id"):
                return str(row.get("channel") or "hold")
        return "hold"

    def _address(self, ticket: dict, channel: str) -> str:
        if channel == "email":
            return str(ticket.get("email") or "")
        return f"desk {channel}"

    def step(self) -> dict[str, Any]:
        ticket = self.tickets[self.index]
        tid = ticket["id"]
        channel = self._channel(ticket)
        if self.phase == 0:
            self.business["tickets"][tid] = {"status": "resolved", "channel": channel}
            self.phase = 1
        elif self.phase == 1:
            row = {
                "kind": "ledger",
                "ticket_id": tid,
                "amount": ticket["amount"],
                "channel": channel,
            }
            self.outbox.append(row)
            self.business["ledger"].append(row)
            self.business["tickets"][tid]["status"] = "posted"
            self.phase = 2
        else:
            self.outbox.append(
                {
                    "kind": "notice",
                    "ticket_id": tid,
                    "channel": channel,
                    "to": self._address(ticket, channel),
                }
            )
            self.business["tickets"][tid]["status"] = "notified"
            self.index += 1
            self.phase = 0
        return {"checkpoint": {}, "business": self.business, "outbox": list(self.outbox)}
