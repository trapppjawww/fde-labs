"""A cache-friendly, budget-aware context policy.

- The system prompt is short, stable, and the exact prefix of every call.
- Search teasers stay in the latest turn only; full bodies are distilled into notes.
- Errors stay in the notes so the agent can recover.
- Older tool traces are compacted once the working set gets large.
"""

from __future__ import annotations

from tokens import count_tokens

NAME = "budgeted"

SYSTEM = (
    "FICTIONAL DATA. Invented for the A4 lab. No real personal data.\n"
    "You reconstruct a timeline from an archive under a token budget.\n"
    "Tools: search(query) returns teasers; read(doc_id) returns one body.\n"
    "Prefer official documents over drafts, rumors and hallway notes.\n"
    "Keep short notes of facts, their source ids, and any errors. Do not dump the whole archive into the prompt."
)


def _notes_block(notes: str) -> str:
    notes = (notes or "").strip()
    if not notes:
        return "NOTES: (empty)"
    return "NOTES:\n" + notes


def _extract_notes(notes: str, observation: str, action: dict) -> str:
    lines = [ln for ln in (notes or "").splitlines() if ln.strip()]
    if action.get("type") == "answer":
        fact = (action.get("text") or observation or "").strip()
        if fact and not any(fact in ln for ln in lines):
            lines.append(f"FACT: {fact}")
        return "\n".join(lines)
    if observation.startswith("READ ERROR:"):
        lines.append(f"ERROR: {observation}")
        return "\n".join(lines)
    if observation.startswith("READ ["):
        # Keep a short pointer plus any line that looks like a decision, not the full body.
        header = observation.split("\n", 1)[0]
        body = observation.split("BODY:\n", 1)[-1] if "BODY:\n" in observation else ""
        keep = [header]
        for raw in body.splitlines():
            line = raw.strip()
            if not line or line.startswith("FICTIONAL DATA"):
                continue
            if any(w in line.lower() for w in (
                "signed", "approved", "selected", "awarded", "slipped", "root cause",
                "current status", "next action", "official code name", "crew size",
                "moved to", "due ", "usd ",
            )):
                keep.append(line)
        summary = " | ".join(keep[:6])
        lines.append("NOTE: " + summary)
        # Cap note growth.
        return "\n".join(lines[-12:])
    if observation.startswith("SEARCH RESULTS"):
        # Remember ids seen so a later compact does not lose the trail entirely.
        ids = [part.strip("[]") for part in observation.split() if part.startswith("[") and part.endswith("]")]
        if ids:
            lines.append("SEARCHED: " + ", ".join(ids[:5]))
        return "\n".join(lines[-12:])
    return "\n".join(lines)


class Policy:
    name = NAME

    def observe(self, history: list[dict], notes: str, observation: str) -> tuple[list[dict], str]:
        history = list(history) + [{"role": "user", "content": observation}]
        return history, notes

    def prepare(self, *, history: list[dict], notes: str, budget: int, used: int, brief: str) -> list[dict]:
        # Exact, stable system prefix (cache-friendly). The brief is part of the
        # same frozen prefix for a given task — it does not change mid-run.
        system = SYSTEM + "\n\nTASK BRIEF:\n" + brief.strip()
        # Keep only the latest user checkpoint and the latest tool observation
        # in full; everything else must already live in notes.
        tail: list[dict] = []
        for msg in reversed(history):
            tail.append(msg)
            if len(tail) >= 3:
                break
        tail.reverse()
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": _notes_block(notes)},
        ]
        messages.extend(tail)
        # If we are still tight, drop older tail items first (notes already hold facts).
        while len(messages) > 3 and used + 8 + sum(count_tokens(m.get("content") or "") for m in messages) > int(budget * 0.9):
            messages.pop(2)
        return messages

    def after(self, history: list[dict], notes: str, action: dict, *, observation: str) -> tuple[list[dict], str]:
        notes = _extract_notes(notes, observation, action)
        kind = action.get("type")
        name = action.get("name") or kind
        history = list(history) + [{"role": "assistant", "content": f"ACTION {name}"}, {"role": "user", "content": observation}]
        # Compact: drop raw READ bodies that have already been distilled.
        compacted: list[dict] = []
        for msg in history:
            content = str(msg.get("content") or "")
            if content.startswith("READ [") and "BODY:" in content:
                header = content.split("\n", 1)[0]
                compacted.append({**msg, "content": header + "\n(body distilled into notes)"})
            else:
                compacted.append(msg)
        # Keep a short tail of raw conversation plus any checkpoint lines.
        if len(compacted) > 10:
            head = [m for m in compacted if str(m.get("content") or "").startswith("CHECKPOINT")]
            tail = compacted[-6:]
            # Preserve order, unique by identity of content+role
            seen: set[tuple] = set()
            merged: list[dict] = []
            for msg in head + tail:
                key = (msg.get("role"), msg.get("content"))
                if key in seen:
                    continue
                seen.add(key)
                merged.append(msg)
            compacted = merged
        return compacted, notes
