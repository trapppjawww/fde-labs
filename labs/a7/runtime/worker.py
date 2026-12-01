"""One focused worker: JIT search/read on a single question, then answer or stop."""

from __future__ import annotations

from tokens import count_messages, count_tokens

from runtime.formatters import format_read, format_search
from runtime.stub import StubModel

MAX_STEPS = 6
SYSTEM = "You answer one research question from an archive. Search, then read a source. Teasers do not contain the answer."


def run_worker(archive, slice_: dict, *, effort: str = "deep") -> dict:
    """Run a single-question JIT worker. Does not charge a host clock; the caller does."""
    model = StubModel()
    history: list[dict] = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": slice_["question"]}]
    tokens = 0
    steps = 0
    answer = ""
    log: list[dict] = []
    while steps < MAX_STEPS:
        steps += 1
        prompt_tokens = count_messages(history)
        tokens += prompt_tokens
        action = model.complete(history, checkpoint=slice_)
        if action["type"] == "answer":
            answer = action["text"]
            tokens += count_tokens(answer)
            log.append({"action": "answer", "text": answer})
            break
        if action["type"] == "tool" and action["name"] == "search":
            hits = archive.search(action["args"]["query"])
            text = format_search(hits)
            tokens += count_tokens(text)
            history.append({"role": "user", "content": text})
            log.append({"action": "search", "hits": [h["id"] for h in hits]})
            if effort == "light":
                # Light effort stops after teasers — they do not leak the answer.
                break
            continue
        if action["type"] == "tool" and action["name"] == "read":
            if effort == "light":
                break
            payload = archive.read(action["args"]["doc_id"])
            text = format_read(payload)
            tokens += count_tokens(text)
            history.append({"role": "user", "content": text})
            log.append({"action": "read", "doc_id": action["args"]["doc_id"]})
            continue
        break
    return {"answer": answer, "tokens": tokens, "steps": steps, "log": log, "slice_id": slice_.get("id")}
