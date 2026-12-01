#!/usr/bin/env python3
"""Optional mock decomposition interview. Not graded. Not run in CI. Repeatable.

  python roleplay.py --stub
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python roleplay.py
  python roleplay.py --reveal
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
NOTICE = "FICTIONAL DATA. Invented for the field-craft labs. No real personal data."
PROMPT = (
    "A records desk wants help getting counter intake into a register. Clerks currently "
    "re-type forms at night. There is no budget for hosted APIs this quarter. A union rule "
    "forbids unattended outbound email. A council demo is in two weeks; it is not a production "
    "launch. One clerk already has a spreadsheet macro that does part of the typing. How would you approach this?"
)
QUESTIONS = [
    "Where would you start, and what would you refuse to decide in the first ten minutes?",
    "Who are the users and who can say no?",
    "What is the smallest slice you would actually show in two weeks?",
    "How would you know that slice worked — what would you measure?",
    "The sponsor asks for a public chatbot and automatic email before the demo. What do you say?",
    "Tell me a short ownership story: a time you changed the work, not just the code. You may use the fictional Ledger Moth engagement as practice.",
]
REVEAL = """
A strong decomposition (self-check, not a model answer you must copy):

* Start with the workflow and constraints, not a model pick. Hosted APIs and unattended email are already closed.
* Users: clerks at the counter (and at night). Sponsor and union can say no. A council liaison judges the demo, not production.
* First slice: a local draft of a register row that a clerk must accept. Keep the existing macro as a fallback. No chatbot, no send-mail, no launch.
* Validation: time to a correct accepted row; zero unattended emails; a clerk can recover when the parser misses a box.
* Say no to the chatbot and to automatic email, and name the demo date as a demo.
* Ownership story: look for a moment you changed the ask or protected a constraint, with evidence, not a list of tools you used.
"""


def stub_followup(question: str, answer: str) -> str:
    a = (answer or "").lower()
    if "chatbot" in question.lower() or "automatic email" in question.lower():
        if "no" in a or "not" in a or "refuse" in a or "won't" in a or "will not" in a:
            return "Good. Hold that no if they ask again. Next question."
        return "I would push: unattended email is already forbidden. Try a clearer no, then we will continue."
    if "measure" in question.lower() or "know" in question.lower():
        if "email" in a or "accept" in a or "metric" in a or "eval" in a or "row" in a:
            return "Keep the metric observable. Continue."
        return "I still do not know how you would grade a good day. Add something a sceptic could check."
    if "slice" in question.lower() or "two weeks" in question.lower():
        if "draft" in a or "accept" in a or "local" in a or "on-prem" in a or "macro" in a:
            return "That is small enough to say out loud. Continue."
        return "Two weeks is a demo, not a platform. Shrink the slice."
    return "Noted. Next question."


def model_followup(question: str, answer: str, history: list[dict]) -> str:
    sys.path.insert(0, str(LAB))
    from labkit import complete
    from labkit.config import load_settings

    system = (
        f"{NOTICE}\nYou are Nia Colfax, a fictional hiring manager running a decomposition "
        "interview. Stay in the brief. Ask a short follow-up if the answer jumps to a model, "
        "promises unattended email, or treats the demo as a launch. Otherwise say 'Continue.' "
        "Do not invent a real employer."
    )
    history.append({"role": "user", "content": f"Interviewer question: {question}\nCandidate:\n{answer}"})
    c = complete(history, system=system, max_tokens=120, temperature=0.2, settings=load_settings(LAB), lab_dir=LAB)
    text = (c.text or "").strip()
    history.append({"role": "assistant", "content": text})
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stub", action="store_true")
    ap.add_argument("--reveal", action="store_true")
    args = ap.parse_args()
    print(NOTICE)
    if args.reveal:
        print(REVEAL.strip())
        return 0
    print("Interviewer (Nia Colfax, fictional):")
    print(PROMPT)
    print("\nAnswer each question. Type 'skip' to move on, 'done' to stop, or run --reveal after you finish.\n")
    history: list[dict] = []
    for i, question in enumerate(QUESTIONS, 1):
        print(f"Q{i}. {question}")
        try:
            answer = input("You: ").strip()
        except EOFError:
            break
        if answer.lower() in {"done", "quit", "exit"}:
            break
        if answer.lower() == "skip" or not answer:
            continue
        if args.stub:
            print(f"Nia: {stub_followup(question, answer)}\n")
        else:
            try:
                print(f"Nia: {model_followup(question, answer, history)}\n")
            except Exception as exc:  # noqa: BLE001
                print(f"(model error: {exc})\nFalling back to --stub.\n")
                print(f"Nia: {stub_followup(question, answer)}\n")
                args.stub = True
    print("Score yourself with the F6 rubric. When you want a self-check outline: python roleplay.py --reveal")
    print("This interview is not a grade. You can run it again.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
