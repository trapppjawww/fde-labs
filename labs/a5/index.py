"""Build the chunk list for a lab target."""

from __future__ import annotations

from pathlib import Path

from corpus import LAB, load_docs
from labkit.target import load, target_name


def build_chunks(lab: Path = LAB, target: str | None = None) -> list[dict]:
    chunk = load(lab, "chunk", target=target or target_name())
    chunks: list[dict] = []
    for doc in load_docs(lab):
        chunks.extend(chunk.chunk_document(doc))
    return chunks
