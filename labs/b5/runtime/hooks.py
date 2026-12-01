"""Hooks a team harness can install. Local only; no vendor CLI required."""

from __future__ import annotations

import re
from typing import Callable

SECRET = re.compile(r"desk-token-fictional-[0-9]+", re.I)


class HookDenied(Exception):
    pass


def check_secret(path: str, content: str) -> str | None:
    if SECRET.search(content) or SECRET.search(path):
        return f"hook denied secret-shaped token in {path}"
    return None


class HookSet:
    def __init__(self, *, block_secrets: bool = False, require_tests_in_pr: bool = False) -> None:
        self.block_secrets = block_secrets
        self.require_tests_in_pr = require_tests_in_pr
        self.denied: list[str] = []

    def pre_write(self, path: str, content: str) -> str | None:
        if self.block_secrets:
            msg = check_secret(path, content)
            if msg:
                self.denied.append(msg)
                return msg
        return None

    def pre_pr(self, files: list[str], body: str) -> str | None:
        if self.block_secrets:
            msg = check_secret("PR.md", body)
            if msg:
                self.denied.append(msg)
                return msg
        if self.require_tests_in_pr:
            if not any("test" in f.lower() for f in files):
                msg = "hook denied PR without a test file"
                self.denied.append(msg)
                return msg
        return None
