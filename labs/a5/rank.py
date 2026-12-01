"""Deterministic rankers: BM25, a hashed n-gram vector stand-in, cosine, and RRF.

The vector function is not a neural embedding. It is a signed-hash bag of word
unigrams, word bigrams and character trigrams, so the lab stays $0, offline and
stdlib-only. The retrieve() interface is the same one you'd wrap around a real
embedding model later. Character n-grams help a little on the OCR typo cases;
BM25 will still win on clean keyword queries. Hybrid search is how you combine them.
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter

from textutil import tokenize

BM25_K1 = 1.2
BM25_B = 0.75
RRF_K = 60
EMBED_DIM = 256


def bm25_scores(query: str, docs: list[str], *, k1: float = BM25_K1, b: float = BM25_B) -> list[float]:
    """BM25 scores for `query` against a list of document (or chunk) strings."""
    q = tokenize(query)
    if not q or not docs:
        return [0.0] * len(docs)
    toks = [tokenize(d) for d in docs]
    n = len(toks)
    avgdl = sum(len(t) for t in toks) / n
    df: Counter[str] = Counter()
    for t in toks:
        df.update(set(t))
    idf = {term: math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5)) for term in set(q)}
    out = []
    q_counts = Counter(q)
    for t in toks:
        dl = len(t) or 1
        tf = Counter(t)
        s = 0.0
        for term, qf in q_counts.items():
            if term not in idf:
                continue
            freq = tf[term]
            den = freq + k1 * (1 - b + b * dl / avgdl)
            s += idf[term] * (freq * (k1 + 1) / den) * qf
        out.append(s)
    return out


def _add(vec: list[float], token: str, dim: int) -> None:
    digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
    idx = int.from_bytes(digest[:4], "little") % dim
    sign = 1.0 if digest[4] % 2 == 0 else -1.0
    vec[idx] += sign


def embed(text: str, dim: int = EMBED_DIM) -> list[float]:
    """Unit-length hashed n-gram vector. Deterministic, no model."""
    vec = [0.0] * dim
    words = tokenize(text)
    for w in words:
        _add(vec, "w:" + w, dim)
    for a, b in zip(words, words[1:]):
        _add(vec, "b:" + a + "_" + b, dim)
    compact = "".join(words)
    for i in range(len(compact) - 2):
        _add(vec, "c:" + compact[i : i + 3], dim)
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def rrf(rank_lists: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """Reciprocal rank fusion. Each input is a list of ids in rank order (best first)."""
    scores: dict[str, float] = {}
    for ranked in rank_lists:
        for i, item in enumerate(ranked):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + i + 1)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))
