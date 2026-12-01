"""Replace emails and phone numbers with placeholders before they are written on a span.

Keep this conservative: a missed email in a trace is a leak, a slightly over-redacted
order id is not. Used by the instrumentation and covered by tests that search the export.
"""

from __future__ import annotations

import json
import re

EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,}\b")
# +1-555-0101, (555) 010-1001, 555.010.1001, 5550101001
PHONE = re.compile(r"(?<!\w)(?:\+?1[\s.\-]?)?(?:\(?\d{3}\)?[\s.\-]?)\d{3}[\s.\-]?\d{4}(?!\w)")


def redact_text(text: str) -> str:
    text = EMAIL.sub("[EMAIL]", text)
    return PHONE.sub("[PHONE]", text)


def redact(value):
    """Redact strings inside dicts, lists and JSON-looking strings, recursively."""
    if value is None or isinstance(value, (int, float, bool)):
        return value
    if isinstance(value, str):
        out = redact_text(value)
        # If this was a JSON payload, try to walk it so nested fields are redacted too.
        if out[:1] in "{[":
            try:
                return json.dumps(redact(json.loads(out)))
            except ValueError:
                return out
        return out
    if isinstance(value, list):
        return [redact(v) for v in value]
    if isinstance(value, dict):
        return {k: redact(v) for k, v in value.items()}
    return redact_text(str(value))
