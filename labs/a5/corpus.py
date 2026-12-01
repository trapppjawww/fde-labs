"""Load the Initech knowledge dump, principals, and eval questions."""

from __future__ import annotations

import json
from pathlib import Path

LAB = Path(__file__).resolve().parent


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def load_manifest(lab: Path = LAB) -> dict:
    return json.loads((lab / "data" / "manifest.json").read_text(encoding="utf-8"))


def load_docs(lab: Path = LAB) -> list[dict]:
    """Each doc: id, path, title, groups, users, version, deprecated, kind, text."""
    man = load_manifest(lab)
    dump = lab / "data" / "dump"
    out = []
    for meta in man["documents"]:
        raw = (dump / meta["path"]).read_bytes()
        doc = dict(meta)
        doc["bytes"] = raw
        # text is filled later by the parser; stash raw for now
        if meta["path"].endswith(".pdf"):
            doc["raw"] = raw
            doc["text"] = ""  # parser fills this
        else:
            doc["raw"] = raw
            doc["text"] = raw.decode("utf-8")
        out.append(doc)
    return out


def load_principals(lab: Path = LAB) -> dict[str, dict]:
    man = load_manifest(lab)
    return {p["id"]: p for p in man["principals"]}


def load_questions(split: str, lab: Path = LAB) -> list[dict]:
    return read_jsonl(lab / "data" / f"questions_{split}.jsonl")


def allowed(principal: dict, doc: dict) -> bool:
    """A document marked groups=['public'] is world-readable. Otherwise need a group or user match."""
    groups = set(doc.get("groups") or [])
    if "public" in groups:
        return True
    if principal.get("id") in (doc.get("users") or []):
        return True
    return bool(groups & set(principal.get("groups") or []))
