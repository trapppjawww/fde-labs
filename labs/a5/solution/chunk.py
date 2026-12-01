"""Parse messy documents and split them into overlapping, heading-aware chunks."""

from __future__ import annotations

import re

from textutil import drop_running_headers, extract_pdf, strip_html, tokenize

TARGET = 80  # tokens
OVERLAP = 20


def parse_document(doc: dict) -> str:
    kind = doc.get("kind") or ""
    path = doc.get("path") or ""
    if kind == "pdf" or path.endswith(".pdf"):
        text = extract_pdf(doc["raw"])
    elif kind == "html" or path.endswith(".html"):
        text = strip_html(doc["text"] or doc["raw"].decode("utf-8", errors="replace"))
    else:
        text = doc["text"] or doc["raw"].decode("utf-8", errors="replace")
    return drop_running_headers(text).strip()


def _split_blocks(text: str) -> list[str]:
    # keep headings with the paragraph that follows
    parts = re.split(r"\n{2,}", text)
    return [p.strip() for p in parts if p.strip()]


def chunk_document(doc: dict) -> list[dict]:
    text = parse_document(doc)
    blocks = _split_blocks(text) or [text]
    chunks: list[dict] = []
    buf: list[str] = []
    buf_tok = 0

    def flush() -> None:
        nonlocal buf, buf_tok
        if not buf:
            return
        body = "\n\n".join(buf).strip()
        if not body:
            buf, buf_tok = [], 0
            return
        n = len(chunks)
        chunks.append({
            "chunk_id": f"{doc['id']}#c{n}",
            "doc_id": doc["id"],
            "title": doc.get("title") or doc["id"],
            "version": doc.get("version") or 1,
            "deprecated": bool(doc.get("deprecated")),
            "groups": list(doc.get("groups") or []),
            "users": list(doc.get("users") or []),
            "kind": doc.get("kind"),
            "text": body,
        })
        # overlap: keep the tail tokens of this chunk as the start of the next
        toks = tokenize(body)
        if OVERLAP and len(toks) > OVERLAP:
            tail = " ".join(toks[-OVERLAP:])
            buf, buf_tok = [tail], OVERLAP
        else:
            buf, buf_tok = [], 0

    for block in blocks:
        n = len(tokenize(block))
        if buf and buf_tok + n > TARGET:
            flush()
        buf.append(block)
        buf_tok += n
        if buf_tok >= TARGET:
            flush()
    flush()
    return chunks
