from __future__ import annotations


def format_search(hits: list[dict]) -> str:
    if not hits:
        return "SEARCH RESULTS: none"
    lines = ["SEARCH RESULTS (teasers only; read a document to see its body):"]
    for hit in hits:
        lines.append(f"- [{hit['id']}] {hit['title']}: {hit['teaser']}")
    return "\n".join(lines)


def format_read(payload: dict) -> str:
    if payload.get("error"):
        return f"READ ERROR: {payload['error']}"
    return f"READ [{payload['id']}] {payload['title']}\nBODY:\n{payload['body']}"
