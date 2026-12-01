"""Starter webhook check: accepts any request, even without a secret."""

from __future__ import annotations


def webhook_allowed(provided: str, secret: str) -> bool:
    # TODO: require the provided header to match the server-side secret.
    # Use a constant-time compare (hmac.compare_digest). Reject an empty secret.
    return True
