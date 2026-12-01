#!/usr/bin/env python3
"""Optional discovery role-play with a fictional customer persona.

Not graded. Not run in CI. Use a stub (no model, $0), Ollama, recorded fixtures,
or your own model through labkit. Never put a key in this folder.

  python roleplay.py --stub
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python roleplay.py
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
NOTICE = "FICTIONAL DATA. Invented for the field-craft labs. No real personal data."


def load_persona() -> dict:
    return json.loads((LAB / "persona.json").read_text(encoding="utf-8"))


def stub_reply(question: str, persona: dict, revealed: set[str]) -> str:
    q = (question or "").lower()
    words = set(re.findall(r"[a-z0-9]+", q))
    hits = []
    for fact in persona["hidden_facts"]:
        cues = {c.lower() for c in fact["cues"]}
        if words & {c.split()[0] for c in cues} or any(c in q for c in fact["cues"]):
            hits.append(fact)
    if not hits:
        return "I am not sure I follow. Can you ask about the workflow, the constraints, or who is involved?"
    # Share at most one new fact; be slightly evasive on the rest.
    fact = next((f for f in hits if f["id"] not in revealed), hits[0])
    revealed.add(fact["id"])
    return fact["fact"]


def model_reply(question: str, history: list[dict], persona: dict) -> str:
    sys.path.insert(0, str(LAB))
    from labkit import complete
    from labkit.config import load_settings

    hidden = "\n".join(f"- {f['fact']}" for f in persona["hidden_facts"])
    system = (
        f"{NOTICE}\n{persona['style']}\n"
        f"You work at {persona['company']}. The original ask was: {persona['project_ask']}.\n"
        f"Hidden facts you will not volunteer, but will confirm if asked clearly:\n{hidden}\n"
        "Keep replies short. Do not dump every fact in one turn."
    )
    history.append({"role": "user", "content": question})
    c = complete(history, system=system, max_tokens=180, temperature=0.2, settings=load_settings(LAB), lab_dir=LAB)
    text = (c.text or "").strip()
    history.append({"role": "assistant", "content": text})
    return text


def reveal(persona: dict) -> None:
    print("\n--- Hidden facts (self-check; this is not a grade) ---")
    for fact in persona["hidden_facts"]:
        print(f"* {fact['id']}: {fact['fact']}")
    print("Compare these to your problem statement and stakeholder map.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Ungraded discovery role-play. Fictional customer only.")
    ap.add_argument("--stub", action="store_true", help="deterministic persona, no model, $0")
    ap.add_argument("--reveal", action="store_true", help="print hidden facts and exit")
    args = ap.parse_args()
    persona = load_persona()
    print(NOTICE)
    if args.reveal:
        reveal(persona)
        return 0
    print(persona["brief"])
    print("Type your questions. Type 'done' when you are ready to write a problem statement, or 'reveal' to see the hidden facts.\n")
    history: list[dict] = []
    revealed: set[str] = set()
    while True:
        try:
            question = input("You: ").strip()
        except EOFError:
            break
        if not question:
            continue
        low = question.lower()
        if low in {"quit", "exit", "done"}:
            break
        if low == "reveal":
            reveal(persona)
            return 0
        if args.stub:
            reply = stub_reply(question, persona, revealed)
        else:
            try:
                reply = model_reply(question, history, persona)
            except Exception as exc:  # noqa: BLE001 — show a useful labkit error, no traceback dump of env
                print(f"(model error: {exc})\nTry --stub for a $0 path with no key.")
                continue
        print(f"Maren: {reply}\n")
    print("\nNext: write a problem statement and a stakeholder map, then score yourself with the F1 rubric on the course site.")
    print("When you want the hidden facts: python roleplay.py --reveal")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
