"""A tiny token stream used to show time-to-first-byte vs total time.

Delays are local sleeps. Any ttfb you measure from this helper is measured
on this box, not a hosted-API time-to-first-token.
"""

from __future__ import annotations

import time


def stream_text(text: str, *, chunk: int = 12, delay_ms: int = 2) -> tuple[str, float, float]:
    """Yield ``chunk``-sized pieces, sleeping ``delay_ms`` before each one.

    Returns (text, ttfb_ms, total_ms). ttfb is the wait until the first piece.
    """
    t0 = time.perf_counter()
    ttfb_ms = 0.0
    parts: list[str] = []
    step = max(1, int(chunk))
    body = text or ""
    if not body:
        return "", 0.0, (time.perf_counter() - t0) * 1000
    for i in range(0, len(body), step):
        if delay_ms:
            time.sleep(delay_ms / 1000)
        if not parts:
            ttfb_ms = (time.perf_counter() - t0) * 1000
        parts.append(body[i : i + step])
    total_ms = (time.perf_counter() - t0) * 1000
    return "".join(parts), ttfb_ms, total_ms
