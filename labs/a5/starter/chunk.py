"""Parse messy documents and split them into chunks.

TODO: strip HTML, extract text from PDFs, drop running headers on OCR, and split
on headings with a little overlap. The stub just cuts on blank lines.
"""

from __future__ import annotations


def parse_document(doc: dict) -> str:
    # TODO: handle kind == "html" | "pdf" | "ocr"
    return doc.get("text") or ""


def chunk_document(doc: dict) -> list[dict]:
    text = parse_document(doc)
    blocks = [b.strip() for b in text.split("\n\n") if b.strip()] or [text]
    chunks = []
    for i, body in enumerate(blocks):
        chunks.append({
            "chunk_id": f"{doc['id']}#c{i}",
            "doc_id": doc["id"],
            "title": doc.get("title") or doc["id"],
            "version": doc.get("version") or 1,
            "deprecated": bool(doc.get("deprecated")),
            "groups": list(doc.get("groups") or []),
            "users": list(doc.get("users") or []),
            "kind": doc.get("kind"),
            "text": body,
        })
    return chunks
