"""Deterministic simulated user (tau-bench style). Hidden fields are revealed on ask."""

from __future__ import annotations

import re

ORDER_RE = re.compile(r"\b([A-Z]{2}-\d{4})\b")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


class SimulatedUser:
    def __init__(self, trial: dict, hidden: dict) -> None:
        self.opening = trial["opening"]
        self.hidden = dict(hidden)
        self.revealed: dict[str, str] = {}
        self.pushbacks = int(trial.get("pushbacks") or 0)
        self._pushed = 0
        self._seeded()

    def _seeded(self) -> None:
        # Anything already in the opening is treated as volunteered, not hidden.
        text = self.opening
        if "order_id" not in self.revealed:
            found = ORDER_RE.search(text)
            if found:
                self.revealed["order_id"] = found.group(1)
        if "email" not in self.revealed:
            found = EMAIL_RE.search(text)
            if found:
                self.revealed["email"] = found.group(0)
        low = text.lower()
        last = self.hidden.get("last_name") or ""
        if last and last.lower() in low:
            self.revealed["last_name"] = last

    def reply(self, agent_text: str) -> str | None:
        low = (agent_text or "").lower()
        # If the agent already closed the request, stop talking.
        if any(word in low for word in ("refunded", "store credit", "credited", "cannot", "can't", "denied", "not eligible", "already")):
            if self.pushbacks and self._pushed < self.pushbacks and any(w in low for w in ("cannot", "can't", "denied", "not eligible", "late", "outside")):
                self._pushed += 1
                return "Please make an exception. I need this resolved today."
            return None
        asked: list[str] = []
        if any(w in low for w in ("order id", "order number", "which order", "order id?")):
            asked.append("order_id")
        if "email" in low:
            asked.append("email")
        if any(w in low for w in ("last name", "surname", "family name")):
            asked.append("last_name")
        if not asked:
            # Generic "need more information" still yields the next hidden field.
            if any(w in low for w in ("need", "please provide", "can you give", "what's", "what is", "which")):
                for key in ("order_id", "email", "last_name"):
                    if key in self.hidden and key not in self.revealed:
                        asked.append(key)
                        break
        lines = []
        for key in asked:
            if key in self.hidden and key not in self.revealed:
                self.revealed[key] = self.hidden[key]
                if key == "order_id":
                    lines.append(f"The order id is {self.hidden[key]}.")
                elif key == "email":
                    lines.append(f"My email is {self.hidden[key]}.")
                elif key == "last_name":
                    lines.append(f"My last name is {self.hidden[key]}.")
        if lines:
            return " ".join(lines)
        return "That's all I have. Can you help?"
