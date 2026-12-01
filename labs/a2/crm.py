"""A tiny in-memory CRM shared by both tool sets, plus lookup helpers.

Every task starts from a fresh copy of data/crm.json, so runs never affect each other.
Tools raise ToolError for anything the caller can fix; the agent loop turns that into
an observation the model reads. Any other exception is a crash and is counted as one.
"""

from __future__ import annotations

import copy
import datetime as dt
import difflib
import json
import re
from pathlib import Path

LAB = Path(__file__).resolve().parent
STAGES = ["prospecting", "qualified", "proposal", "negotiation", "closed_won", "closed_lost"]
OPEN_STAGES = STAGES[:4]
_BASE = json.loads((LAB / "data" / "crm.json").read_text(encoding="utf-8"))


class ToolError(Exception):
    """A problem the model can fix by calling the tool differently."""


class CRM:
    def __init__(self, data: dict | None = None):
        self.data = copy.deepcopy(data or _BASE)
        self.writes: list[dict] = []  # every change, for grading

    # ---- raw access
    @property
    def today(self) -> dt.date:
        return dt.date.fromisoformat(self.data["today"])

    def table(self, name: str) -> list[dict]:
        return self.data[name]

    def by_id(self, rid: str) -> dict | None:
        for t in ("contacts", "companies", "deals", "notes", "tasks", "reps"):
            for r in self.data[t]:
                if r["id"] == rid:
                    return r
        return None

    def company(self, cid: str) -> dict | None:
        return next((c for c in self.data["companies"] if c["id"] == cid), None)

    def rep(self, uid: str) -> dict | None:
        return next((r for r in self.data["reps"] if r["id"] == uid), None)

    # ---- writes (all go through here so grading can see them)
    def set_field(self, rid: str, field: str, value) -> dict:
        rec = self.by_id(rid)
        if rec is None:
            raise KeyError(rid)
        old = rec.get(field)
        rec[field] = value
        self.writes.append({"op": "set", "id": rid, "field": field, "old": old, "new": value})
        return rec

    def add(self, table: str, rec: dict) -> dict:
        prefix = {"notes": "nt_", "tasks": "tk_"}[table]
        nums = [int(r["id"].split("_")[1]) for r in self.data[table]]
        rec = {"id": f"{prefix}{max(nums, default=0) + 1}", **rec}
        self.data[table].append(rec)
        self.writes.append({"op": "add", "table": table, "record": rec})
        return rec


# ---- lookup helpers (use them in your tool set; they are not the design work)

def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9@. ]+", " ", str(s).lower()).strip()


def fuzzy(items: list[dict], query: str, keys=("name",), cutoff: float = 0.6) -> list[tuple[float, dict]]:
    """Rank records by how well any of ``keys`` matches ``query`` (substring beats similarity)."""
    q = norm(query)
    if not q:
        return []
    scored = []
    for it in items:
        best = 0.0
        for k in keys:
            v = norm(it.get(k, ""))
            if not v:
                continue
            if q == v:
                s = 1.0
            elif q in v or all(w in v for w in q.split()):
                s = 0.9
            else:
                s = max(difflib.SequenceMatcher(None, q, v).ratio(),
                        max((difflib.SequenceMatcher(None, q, w).ratio() for w in v.split()), default=0) * 0.85)
            best = max(best, s)
        if best >= cutoff:
            scored.append((best, it))
    scored.sort(key=lambda x: -x[0])
    return scored


def money(n: float) -> str:
    return f"${n:,.0f}"


def parse_date(value: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(value).strip())
    except ValueError:
        return None
