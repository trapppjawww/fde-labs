"""ACL-aware hybrid retrieval: BM25 + hashed vectors, fused with RRF, then reranked."""

from __future__ import annotations

from corpus import allowed
from rank import bm25_scores, cosine, embed, rrf


def visible_chunks(chunks: list[dict], principal: dict) -> list[dict]:
    return [c for c in chunks if allowed(principal, c)]


def _keyword_ids(query: str, chunks: list[dict]) -> list[str]:
    scores = bm25_scores(query, [c["text"] + " " + c.get("title", "") for c in chunks])
    ranked = sorted(range(len(chunks)), key=lambda i: (-scores[i], chunks[i]["chunk_id"]))
    return [chunks[i]["chunk_id"] for i in ranked if scores[i] > 0] or [chunks[i]["chunk_id"] for i in ranked]


def _vector_ids(query: str, chunks: list[dict], cache: dict) -> list[str]:
    qv = embed(query)
    scored = []
    for c in chunks:
        ev = cache.get(c["chunk_id"])
        if ev is None:
            ev = embed((c.get("title") or "") + "\n" + c["text"])
            cache[c["chunk_id"]] = ev
        scored.append((cosine(qv, ev), c["chunk_id"]))
    scored.sort(key=lambda kv: (-kv[0], kv[1]))
    return [cid for _, cid in scored]


def _rerank(query: str, hits: list[dict]) -> list[dict]:
    q = query.lower()
    def key(c: dict) -> tuple:
        title = (c.get("title") or "").lower()
        text = c["text"].lower()
        terms = [w for w in q.split() if len(w) > 3]
        title_hit = sum(1 for w in terms if w in title)
        body_hit = sum(1 for w in terms if w in text)
        exact = 1 if q.strip() and q.strip() in text else 0
        deprecated = 1 if c.get("deprecated") else 0
        version = -(c.get("version") or 0)
        # Deprecated / superseded docs sort last, even if the title matches well.
        return (deprecated, -exact, -title_hit, -body_hit, version, c["chunk_id"])
    return sorted(hits, key=key)


def retrieve(query: str, principal: dict, chunks: list[dict], k: int = 5,
             mode: str = "hybrid", embed_cache: dict | None = None) -> list[dict]:
    """Return up to k chunks the principal is allowed to see. Never include the rest."""
    pool = visible_chunks(chunks, principal)
    if not pool:
        return []
    cache = embed_cache if embed_cache is not None else {}
    if mode == "keyword":
        order = _keyword_ids(query, pool)
    elif mode == "vector":
        order = _vector_ids(query, pool, cache)
    else:
        fused = rrf([_keyword_ids(query, pool), _vector_ids(query, pool, cache)])
        order = [cid for cid, _ in fused]
    by_id = {c["chunk_id"]: c for c in pool}
    # take a slightly deeper pool, then rerank, then cut to k
    picked = [by_id[cid] for cid in order if cid in by_id][: max(k * 3, k)]
    return _rerank(query, picked)[:k]
