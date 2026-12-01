"""Durable policy: a stateless reducer over a unified checkpoint + business + outbox snapshot."""

from __future__ import annotations

import copy
from typing import Any

from runtime.channel import notice_address, resolve_channel

NAME = "durable"
DEFAULT = "hold"


class Policy:
    name = NAME

    def __init__(self) -> None:
        self.tickets: list[dict] = []
        self.memory: list[dict] = []
        self.checkpoint = {"index": 0, "phase": 0}
        self.business: dict[str, Any] = {"tickets": {}, "ledger": []}
        self.outbox: list[dict] = []
        self.desk = "Desk"

    def launch(self, tickets: list[dict], memory: list[dict], desk: str = "Desk") -> None:
        self.open(None, tickets, memory, desk=desk)

    def resume(self, snapshot: dict | None, tickets: list[dict], memory: list[dict], desk: str = "Desk") -> None:
        self.open(snapshot, tickets, memory, desk=desk)

    def pause(self) -> dict[str, Any]:
        return {
            "checkpoint": copy.deepcopy(self.checkpoint),
            "business": copy.deepcopy(self.business),
            "outbox": copy.deepcopy(self.outbox),
        }

    def open(self, snapshot: dict | None, tickets: list[dict], memory: list[dict], desk: str = "Desk") -> None:
        self.tickets = tickets
        self.memory = memory
        self.desk = desk or "Desk"
        if snapshot:
            self.checkpoint = copy.deepcopy(snapshot.get("checkpoint") or {"index": 0, "phase": 0})
            self.business = copy.deepcopy(snapshot.get("business") or {"tickets": {}, "ledger": []})
            self.outbox = copy.deepcopy(snapshot.get("outbox") or [])
        else:
            self.checkpoint = {"index": 0, "phase": 0}
            self.business = {"tickets": {}, "ledger": []}
            self.outbox = []

    def done(self) -> bool:
        return self.checkpoint["index"] >= len(self.tickets)

    def _channel(self, ticket: dict) -> str:
        return resolve_channel(ticket, self.memory, DEFAULT)

    def step(self) -> dict[str, Any]:
        ticket = self.tickets[self.checkpoint["index"]]
        tid = ticket["id"]
        phase = self.checkpoint["phase"]
        if phase == 0:
            channel = self._channel(ticket)
            self.business.setdefault("tickets", {})[tid] = {"status": "resolved", "channel": channel}
            self.checkpoint["phase"] = 1
        elif phase == 1:
            channel = self.business["tickets"][tid]["channel"]
            effect = {
                "id": f"ledger:{tid}",
                "kind": "ledger",
                "ticket_id": tid,
                "amount": ticket["amount"],
                "channel": channel,
            }
            if not any(e.get("id") == effect["id"] for e in self.outbox):
                self.outbox.append(effect)
                self.business.setdefault("ledger", []).append(effect)
            self.business["tickets"][tid]["status"] = "posted"
            self.checkpoint["phase"] = 2
        else:
            channel = self.business["tickets"][tid]["channel"]
            effect = {
                "id": f"notice:{tid}",
                "kind": "notice",
                "ticket_id": tid,
                "channel": channel,
                "to": notice_address(ticket, channel, self.desk),
            }
            if not any(e.get("id") == effect["id"] for e in self.outbox):
                self.outbox.append(effect)
            self.business["tickets"][tid]["status"] = "notified"
            self.checkpoint["index"] += 1
            self.checkpoint["phase"] = 0
        return self.pause()
