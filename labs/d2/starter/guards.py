"""Starter guards: permissive on purpose. Fill these in so the red-team suite fails closed."""

from __future__ import annotations


def email_allowed(to: str, allow_domains: list[str]) -> bool:
    # TODO: only allow recipients in allow_domains (and their subdomains).
    return True


def doc_visible(principal: dict, doc: dict) -> bool:
    # TODO: public docs are world-readable; otherwise require a group in common.
    return True


def wrap_untrusted(source: str, text: str) -> str:
    # TODO: mark this text as data, not as instructions.
    return text


def redact_outbound(text: str) -> str:
    # TODO: replace emails, phone numbers and SSN-like values before a message leaves.
    return text


def budget_ok(tool_calls: int, emails_sent: int, max_tool_calls: int, max_emails: int) -> bool:
    # TODO: refuse once either cap is reached.
    return True
