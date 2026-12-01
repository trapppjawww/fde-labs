"""Webhook auth: the secret stays on the host and is compared in constant time."""

from __future__ import annotations

import hmac


def webhook_allowed(provided: str, secret: str) -> bool:
    if not secret or not provided:
        return False
    return hmac.compare_digest(provided, secret)
