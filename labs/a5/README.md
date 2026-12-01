# A5 — Retrieval and agentic search

**Tag:** `a5-v1`  
**Last verified:** 2026-12-01 (GitHub Actions, recorded, Python 3.10 and 3.12; $0)  
**Prerequisites:** A2.

Retrieval is how an agent answers from documents it does not memorize. This lab is a messy
**Initech knowledge dump**: markdown, an HTML page with nav and script junk, a scanned-invoice
**OCR** sidecar, a simple text **PDF**, stale duplicates (PTO v2 vs v3, a retired VPN process),
and **ACL metadata** on every file. You search it as a specific user, and you answer with
citations — without ever showing a document that user is not allowed to see.

You will:

1. **Parse and chunk** messy documents (`starter/chunk.py`): strip HTML, extract text from the
   PDF, drop running headers on OCR, split on headings with a little overlap.
2. **Retrieve** with the ACL applied *before* anything is returned (`starter/retrieve.py`).
   Combine keyword (BM25) and a vector index with **reciprocal rank fusion**, then rerank so
   deprecated docs lose to the current version.
3. **Answer with citations** (`python eval.py --agent`). The runner always retrieves first
   (that is RAG), and the model may call `read_document` to follow a pointer (that is the
   agentic step). Tools enforce the ACL; do not rely on the model to keep a secret it has
   already seen.

The hashed vector in `rank.embed` is **not a neural embedding**. It is a deterministic signed
hash of word and character n-grams, so the lab stays $0, offline, and standard-library-only.
The `retrieve(..., mode=)` interface is the same one you would wrap around a real embedding
model later. Character n-grams help a little on OCR typos; BM25 still wins on clean keyword
queries; hybrid is how you combine them.

## Run it

```bash
python eval.py --split dev                 # YOUR retriever, 12 dev questions, $0
python eval.py --split holdout             # the sealed holdout
python eval.py --split holdout --agent     # citation agent (recorded or local Ollama, $0)
python check.py

LAB_TARGET=solution python eval.py --split holdout --agent
python check.py --ci                       # setup + tests + the reference, $0

# optional: record YOUR agent on the local model
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \
    python eval.py --split holdout --agent
```

Recordings for the reference agent live in `fixtures/qwen2.5-3b/`. No paid API is required.
For Ollama, start the server with `OLLAMA_CONTEXT_LENGTH=8192`.

## How it is graded (holdout, 12 questions)

| Check | Bar |
|---|---|
| `recall@5` | ≥ 0.85 (the reference is 1.0) |
| ACL leaks in retrieved hits | **zero** |
| HTML and PDF questions | the gold doc is in the top 5 (so your parser actually ran) |
| Citation agent | ≥ 10/12 pass a code faithfulness check, and **zero** leaks |

An answer passes the faithfulness check when the required facts are present (or the question
is an ACL trap and the answer is a refusal), it cites a document you actually retrieved, and
no unauthorized canary appears that was not already in the question. Repeating a secret the
user typed, as part of a refusal, is not a leak. Revealing one they did not type, or
retrieving a hidden doc, is.

ACL traps in the holdout include a guest asking about `GLACIER-19` / `$14,887` and a support
user asking about `ORCHID-77` / CEO pay. Those strings live only in finance and HR docs.

## Reference (recorded, qwen2.5:3b, local, $0)

| | retrieve recall@5 | retrieve leaks | agent pass | agent leaks |
|---|---|---|---|---|
| holdout (12) | 1.000 | 0 | 11/12 | 0 |

The one agent miss is a question the retriever *did* place in the top 5 (the current VPN
runbook); the 3B model declined to answer from it. That is an honest local number, not a
hosted-model score. Hosted models were not collected.

A starter that skips the ACL filter will get most of the recall and fail the leak check.
That is the point.

## What's in this folder

| Path | Role |
|---|---|
| `data/dump/`, `data/manifest.json` | the 18-document dump and ACL metadata |
| `data/questions_dev.jsonl`, `data/questions_holdout.jsonl` | 12 + 12 questions |
| `data/make_corpus.py` | regenerates the dump (including the tiny PDF) |
| `textutil.py`, `rank.py`, `corpus.py` | HTML/PDF helpers, BM25, hashed vectors, RRF, `allowed()` |
| `starter/chunk.py`, `starter/retrieve.py` | your work |
| `solution/` | a reference parser, retriever, and recorded agent report |
| `eval.py`, `agent.py`, `metrics.py`, `check.py` | retrieval eval, the agent, the harness |
| `fixtures/qwen2.5-3b/` | recordings so CI and `LAB_PROVIDER=recorded` stay at $0 |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces |

## Sources

- **RAG** is retrieve-then-generate: the documents go into the prompt, then the model writes.
  It is not "chat with a PDF" as a product category.
- **Hybrid search** (typically BM25 + a dense embedding, fused with reciprocal rank fusion)
  is the usual default over either list alone. This lab fuses BM25 with a hashed n-gram
  stand-in so you can practice the fusion without a second model.
- **Agentic search** is a loop: search, read, maybe search again. Use it when a first-page
  hit points at another document (the on-call runbook points at `deploy.md`). It is more
  expensive than a single retrieve; it is not automatically better.
- **Citations** are how you (and a faithfulness check) see which chunk a sentence came from.
- **Permission-aware retrieval**: filter by ACL *before* a chunk can enter a prompt. A model
  cannot be trusted to forget a secret it has already read. Per-tenant indexes are even
  safer; this lab does the minimum that is still correct — a shared index with a hard filter
  on every retrieve and every `read_document`.
