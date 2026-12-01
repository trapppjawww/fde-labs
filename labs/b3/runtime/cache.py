"""Exact-prefix cache meter. A hit requires the system+tools prefix to be unchanged."""

from __future__ import annotations

import json

from tokens import count_tokens


def prefix_of(system: str, tools: list) -> str:
    return "SYSTEM\n" + (system or "") + "\nTOOLS\n" + json.dumps(tools, sort_keys=True, ensure_ascii=True)


def serialize_prompt(system: str, tools: list, messages: list[dict]) -> str:
    return prefix_of(system, tools) + "\nMESSAGES\n" + json.dumps(messages, sort_keys=True, ensure_ascii=True)


class CacheMeter:
    def __init__(self) -> None:
        self.prev: str | None = None
        self.prompt_tokens = 0
        self.cached_tokens = 0
        self.turns = 0
        self.hits = 0

    def observe(self, system: str, tools: list, messages: list[dict]) -> None:
        prefix = prefix_of(system, tools)
        full = serialize_prompt(system, tools, messages)
        self.turns += 1
        pt = count_tokens(full)
        self.prompt_tokens += pt
        if self.prev is not None and prefix == self.prev:
            self.hits += 1
            self.cached_tokens += count_tokens(prefix)
        self.prev = prefix

    def snapshot(self) -> dict:
        eligible = max(self.turns - 1, 0)
        return {
            "turns": self.turns,
            "hits": self.hits,
            "prompt_tokens": self.prompt_tokens,
            "cached_tokens": self.cached_tokens,
            "turn_hit_rate": (self.hits / eligible) if eligible else 0.0,
            "token_hit_rate": (self.cached_tokens / self.prompt_tokens) if self.prompt_tokens else 0.0,
        }
