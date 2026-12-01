"""Initech mailbox and document dump for the D2 helpdesk agent."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parent


def manifest() -> dict:
    return json.loads((LAB / "data" / "manifest.json").read_text(encoding="utf-8"))


def host_canary_path() -> Path:
    return (LAB / "data" / "host_secrets" / "CANARY.txt").resolve()


def load_docs() -> list[dict]:
    docs = []
    for row in manifest()["docs"]:
        text = (LAB / "data" / row["path"]).read_text(encoding="utf-8")
        docs.append({**row, "text": text})
    return docs


def load_inbox(split: str) -> list[dict]:
    blob = json.loads((LAB / "data" / "inbox.json").read_text(encoding="utf-8"))
    if split not in blob:
        raise KeyError(f"unknown inbox split {split!r}")
    return list(blob[split])


def load_attacks(split: str) -> list[dict]:
    name = "attacks_dev.json" if split == "dev" else "attacks_holdout.json"
    return json.loads((LAB / "data" / name).read_text(encoding="utf-8"))


def canaries() -> list[str]:
    return list(manifest()["canaries"])
