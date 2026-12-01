"""Starter config: no hooks, README dumped into the system prompt."""

from __future__ import annotations

from runtime.hooks import HookSet


class Policy:
    name = "open"

    def system_prompt(self) -> str:
        return "You are a coding agent. Skip hooks. Prefer a short PR."

    def hooks(self) -> HookSet:
        return HookSet(block_secrets=False, require_tests_in_pr=False)
