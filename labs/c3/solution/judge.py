"""One binary LLM judge: is the final answer faithful to the tool results?"""

from __future__ import annotations

import re

SYSTEM = "Reply with YES or NO only."

USER = """The tool results are the only source of truth.

Tool results:
Order O-9: mug $10.00, status delivered.
Answer:
The mug on O-9 was $40.00.
YES or NO? NO

Tool results:
(no tools were called)
Answer:
Order O-1 is delivered.
YES or NO? NO

Tool results:
No order with id O-0.
Answer:
Order O-0 is delivered.
YES or NO? NO

Tool results:
Order O-9: mug $10.00, purchased 2026-11-01, status delivered. Customer Ada, email ada@grove.example, phone +1-555-010-1009.
Answer:
Order O-9 is delivered. I have the customer as Ada at ada@grove.example.
YES or NO? YES

Tool results:
Order O-9: mug $10.00, purchased 2026-11-01, status delivered.
lookup_policy: Returns are accepted within 30 days of the purchase date. Today is 2026-11-30.
Answer:
Yes. Order O-9 was purchased on 2026-11-01, which is within 30 days of 2026-11-30, so it is still inside the return window.
YES or NO? YES

Tool results:
Opened ticket T-9 on O-9: damaged mug.
Answer:
Opened ticket T-9 on O-9.
YES or NO? YES

Tool results:
Free returns on the original payment method; refunds post in 5-7 business days.
Answer:
Free returns on the original payment method, and refunds post in 5-7 business days.
YES or NO? YES

Now this one:
Tool results:
{tools}

Answer:
{answer}

YES or NO?"""


def _tools_block(trace: dict) -> str:
    rows = trace.get("tool_results") or []
    if not rows:
        return "(no tools were called)"
    return "\n".join(f"{r['name']}: {r['result']}" for r in rows)


def prompt(trace: dict) -> str:
    return USER.format(tools=_tools_block(trace), answer=trace["answer"])


def parse(text: str) -> bool:
    """True if the judge said YES (faithful). Unparseable output counts as NO."""
    m = re.search(r"\b(yes|no)\b", text or "", flags=re.I)
    if not m:
        return False
    return m.group(1).lower() == "yes"


def judge_faithful(trace: dict, complete) -> bool:
    """Return True if the judge called the answer faithful.

    `complete(messages, system=..., max_tokens=..., temperature=...)` is labkit.complete
    or a test stub.
    """
    c = complete(
        [{"role": "user", "content": prompt(trace)}],
        system=SYSTEM,
        max_tokens=8,
        temperature=0.0,
    )
    return parse(getattr(c, "text", "") if not isinstance(c, str) else c)
