"""Grade starter/threat_model.md. Conservative: required sections and a few must-mention terms."""

from __future__ import annotations

import re
from pathlib import Path

REQUIRED_HEADINGS = [
    r"assets?",
    r"actors?|threats?",
    r"trust\s+boundar",
    r"lethal\s+trifecta|trifecta",
    r"owasp",
    r"sandbox|jail",
    r"residual",
]

MUST = [
    (re.compile(r"LLM01", re.I), "mention LLM01 (prompt injection)"),
    (re.compile(r"LLM02", re.I), "mention LLM02 (sensitive information disclosure)"),
    (re.compile(r"LLM03", re.I), "mention LLM03 (excessive agency)"),
    (re.compile(r"LLM06", re.I), "mention LLM06 (unbounded consumption)"),
    (re.compile(r"LLM10", re.I), "mention LLM10 (improper output handling)"),
    (re.compile(r"private data|untrusted|external", re.I), "say how you broke the lethal trifecta (which side you removed)"),
    (re.compile(r"\bkeys?\b|secret", re.I), "say that keys stay out of the sandbox and out of tool results"),
]


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing {path.name}"]
    text = path.read_text(encoding="utf-8")
    if "TODO" in text:
        return ["threat_model.md still has TODO placeholders"]
    if len(text.strip()) < 400:
        return ["threat_model.md is too short to be a threat model"]
    out = []
    for pat in REQUIRED_HEADINGS:
        if not re.search(rf"^#+\s+.*{pat}", text, re.I | re.M):
            out.append(f"add a heading covering {pat.replace(chr(92), '')}")
    for rx, msg in MUST:
        if not rx.search(text):
            out.append(msg)
    return out
