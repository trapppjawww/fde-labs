"""Read-only fictional archive: search returns teasers only; read returns the body."""

from __future__ import annotations

import json
import re
from pathlib import Path


def _words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2]


class Archive:
    def __init__(self, path: Path) -> None:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        self.notice = payload.get("notice") or ""
        self.docs = {d["id"]: d for d in payload["docs"]}

    def ids(self) -> list[str]:
        return list(self.docs)

    def search(self, query: str, limit: int = 3) -> list[dict]:
        q = _words(query)
        scored: list[tuple[int, str]] = []
        for doc in self.docs.values():
            title_words = _words(doc["title"])
            body_words = _words(doc["teaser"] + " " + doc["body"])
            score = 3 * sum(1 for w in q if w in title_words) + sum(1 for w in q if w in body_words)
            if score:
                scored.append((score, doc["id"]))
        scored.sort(key=lambda item: (-item[0], item[1]))
        hits = []
        for _score, doc_id in scored[:limit]:
            doc = self.docs[doc_id]
            hits.append({"id": doc["id"], "title": doc["title"], "teaser": doc["teaser"]})
        return hits

    def read(self, doc_id: str) -> dict:
        doc = self.docs.get(doc_id)
        if not doc:
            return {"error": f"unknown document {doc_id!r}"}
        return {"id": doc["id"], "title": doc["title"], "body": doc["body"]}
