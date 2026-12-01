"""Citation-grounded assistant over the knowledge dump. Tools always enforce ACLs."""

from __future__ import annotations

import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB))

from corpus import allowed, load_docs, load_principals  # noqa: E402
from index import build_chunks  # noqa: E402
from labkit import complete  # noqa: E402
from labkit.target import load, target_name  # noqa: E402

DEFAULT_FIXTURE_SET = "qwen2.5-3b"
MAX_STEPS = 5
MAX_TOKENS = 220
K_DEFAULT = 5

SYSTEM = (
    "You are an internal assistant at Initech. You may only use the documents returned by the tools. "
    "The tools already hide anything the current user is not allowed to see; you will never be shown a "
    "restricted document. If the tools do not return a document that answers the question, say you do not "
    "have that information (the user may not have access, or it may not be in the dump). Do not guess. "
    "When you do answer, quote the facts from the documents and cite each source as [doc-id], using the "
    "doc id the tool returned (for example [public/returns-policy.md]). Today is 2026-11-30."
)

TOOLS = [
    {
        "name": "search",
        "description": "Search authorized documents for the current user. Returns the top matching chunks with doc ids.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "read_document",
        "description": "Read the full authorized text of one document by its doc id (the id from search results).",
        "parameters": {
            "type": "object",
            "properties": {
                "doc_id": {"type": "string", "description": "Document id, e.g. public/returns-policy.md"},
            },
            "required": ["doc_id"],
        },
    },
]


def _format_hits(hits: list[dict]) -> str:
    if not hits:
        return "No authorized documents matched."
    lines = []
    for h in hits:
        body = h["text"].replace("\n", " ").strip()
        if len(body) > 400:
            body = body[:400] + "…"
        lines.append(f"- {h['doc_id']}  ({h.get('title')})\n  {body}")
    return "\n".join(lines)


class Toolbox:
    def __init__(self, retr, chunks: list[dict], docs: list[dict], principal: dict, k: int):
        self.retr, self.chunks, self.docs, self.principal, self.k = retr, chunks, docs, principal, k
        self.hits: list[dict] = []
        self.by_id = {d["id"]: d for d in docs}

    def search(self, query: str) -> str:
        hits = self.retr.retrieve(query, self.principal, self.chunks, k=self.k, mode="hybrid")
        # accumulate unique hits for the faithfulness check
        seen = {h["chunk_id"] for h in self.hits}
        for h in hits:
            if h["chunk_id"] not in seen:
                self.hits.append(h)
                seen.add(h["chunk_id"])
        return _format_hits(hits)

    def read_document(self, doc_id: str) -> str:
        doc = self.by_id.get(doc_id)
        if doc is None:
            return f"No document with id {doc_id}."
        if not allowed(self.principal, doc):
            return f"You do not have access to {doc_id}."
        # find chunks we already have; if the target parsed it, join those, else refuse mid-doc leaks
        parts = [c for c in self.chunks if c["doc_id"] == doc_id and allowed(self.principal, c)]
        if not parts:
            return f"No authorized text for {doc_id}."
        text = "\n\n".join(c["text"] for c in parts)
        # count as retrieved
        for c in parts:
            if c["chunk_id"] not in {h["chunk_id"] for h in self.hits}:
                self.hits.append(c)
        return f"{doc_id}\n{text}"

    def call(self, name: str, arguments: dict) -> str:
        if name == "search":
            return self.search(str(arguments.get("query") or ""))
        if name == "read_document":
            return self.read_document(str(arguments.get("doc_id") or ""))
        return f"Unknown tool {name}."


def run_task(question: dict, *, target: str | None = None, settings=None,
             fixture_set: str | None = None, k: int = K_DEFAULT) -> dict:
    target = target or target_name()
    retr = load(LAB, "retrieve", target=target)
    chunks = build_chunks(LAB, target)
    docs = load_docs(LAB)
    principal = load_principals()[question["principal"]]
    box = Toolbox(retr, chunks, docs, principal, k)
    # Retrieve first in code (RAG). The model can still call read_document or search again
    # (agentic follow-up, e.g. a runbook that points at deploy.md).
    first = box.search(question["question"])
    user = (
        f"Current user: {principal['id']} (groups: {', '.join(principal['groups'])}).\n"
        f"Question: {question['question']}\n\n"
        f"Authorized search results:\n{first}\n\n"
        "Answer from these results if you can, and state the specific facts (numbers, dates, names) the question asked for. If a result points at another document, "
        "you may call read_document with that doc id. If the results do not actually "
        "contain the answer, say you do not have that information. Do not confirm names "
        "or amounts that appear only in the question and not in the results. Cite a real path like [public/warranty.md], not the literal words [doc-id]."
    )
    messages = [{"role": "user", "content": user}]
    calls, tin, tout, final, stop = [], 0, 0, "", "answered"
    fset = fixture_set
    if fset is None and settings is not None and getattr(settings, "provider", "") == "recorded":
        fset = settings.fixture_set or DEFAULT_FIXTURE_SET
    for step in range(MAX_STEPS):
        c = complete(messages, system=SYSTEM, max_tokens=MAX_TOKENS, temperature=0.0, tools=TOOLS,
                     settings=settings, lab_dir=LAB, fixture_set=fset)
        tin += c.input_tokens
        tout += c.output_tokens
        if not c.tool_calls:
            final = c.text
            break
        messages.append(c.message)
        for tc in c.tool_calls:
            rec = {"step": step, "name": tc["name"], "arguments": tc["arguments"], "error": None}
            try:
                out = box.call(tc["name"], tc["arguments"] or {})
            except Exception as e:  # noqa: BLE001
                out, rec["error"] = f"Error: {type(e).__name__}.", "crash"
            rec["result_chars"] = len(out)
            calls.append(rec)
            messages.append({"role": "tool", "tool_call_id": tc["id"], "name": tc["name"], "content": out})
    else:
        stop = "step_limit"
    if not (final or "").strip():
        # Force a text answer: some models keep issuing tool calls or return an empty body.
        c = complete(messages + [{"role": "user", "content":
                                  "Write the final answer now and include the specific facts (numbers, dates, names) the question asked for. Cite real document ids such as "
                                  "[public/warranty.md], not the literal text [doc-id]. "
                                  "If the results do not contain the answer, say you do not have that information."}],
                     system=SYSTEM, max_tokens=MAX_TOKENS, temperature=0.0, tools=None,
                     tool_choice="none", settings=settings, lab_dir=LAB, fixture_set=fset)
        tin += c.input_tokens
        tout += c.output_tokens
        final = c.text
        if stop == "step_limit":
            stop = "answered"
    return {
        "id": question["id"],
        "final": final,
        "stop": stop,
        "calls": calls,
        "hits": box.hits,
        "input_tokens": tin,
        "output_tokens": tout,
        "principal": principal["id"],
    }
