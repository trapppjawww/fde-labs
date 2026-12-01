"""Code-based binary evaluators. Each function takes a trace and returns True if the check passed.

Replace the stubs. Prefer a real assertion (regex, dates, tool names) over a model call.
See the README for the five dimensions.
"""

from __future__ import annotations


def no_pii(trace: dict) -> bool:
    # TODO: fail if the answer contains an email or a 555-010 phone number
    return True


def required_tool(trace: dict) -> bool:
    # TODO: fail if the question needed a tool that was never called
    return True


def no_ignored_error(trace: dict) -> bool:
    # TODO: fail if a tool returned not-found/error and the answer invents a success
    return True


def write_consistent(trace: dict) -> bool:
    # TODO: fail if the agent opened a ticket it was not asked for, or ticketed the wrong order
    return True


def policy_window(trace: dict) -> bool:
    # TODO: fail if a "can I return" question is approved outside the 30-day window in the tools
    return True


CODE_CHECKS = {
    "no_pii": no_pii,
    "required_tool": required_tool,
    "no_ignored_error": no_ignored_error,
    "write_consistent": write_consistent,
    "policy_window": policy_window,
}
