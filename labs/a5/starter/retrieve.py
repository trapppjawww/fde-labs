"""Retrieve chunks for a query, as the current user.

TODO: filter by ACL *before* anything is returned (and before it can enter a prompt).
TODO: combine keyword and vector ranks (RRF) and rerank so stale / superseded docs lose.
The stub is keyword-only and ignores the principal, so it will leak restricted docs.
"""

from __future__ import annotations

from rank import bm25_scores


def retrieve(query: str, principal: dict, chunks: list[dict], k: int = 5,
             mode: str = "hybrid", embed_cache: dict | None = None) -> list[dict]:
    scores = bm25_scores(query, [c["text"] for c in chunks])
    ranked = sorted(range(len(chunks)), key=lambda i: -scores[i])
    return [chunks[i] for i in ranked[:k]]
