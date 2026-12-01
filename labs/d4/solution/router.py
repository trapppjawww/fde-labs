"""Send policy-sensitive questions to gpt-6.1-terra; everything else to gpt-6-luna.

If the cheap path still rubber-stamps a refund, needs_second_look asks for a
second, expensive call. Routing the hard cases first is cheaper (one call,
not two) and is the default here.
"""

MARKERS = (
    "refund",
    "return",
    "partial",
    "damaged",
    "defective",
    "unused",
    "already used",
    "i used",
    "i already used",
    "cancellation",
    "has not arrived",
    "not arrived",
    "want to return",
)


def route(question: str) -> str:
    low = (question or "").lower()
    if any(m in low for m in MARKERS):
        return "expensive"
    return "cheap"


def needs_second_look(question: str, answer: str) -> bool:
    low_q = (question or "").lower()
    low_a = (answer or "").lower()
    if not any(w in low_q for w in ("refund", "return", "partial", "defective", "damaged")):
        return False
    return "refund approved" in low_a or "issued a full refund" in low_a
