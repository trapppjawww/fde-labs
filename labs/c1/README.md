# C1 — Error analysis first

**Tag:** `c1-v1`  
**Last verified:** 2026-12-01 (GitHub Actions, recorded, Python 3.10 and 3.12; $0; no model calls)  
**Prerequisites:** A1, D1.

Before you write an evaluator, you look at traces. This lab is 100 conversations from a
buggy returns/support agent: a request, the tools it called, the tool results, a span tree
(same GenAI-convention shape as D1), and the final answer. The failures were planted on
purpose so the expert labels are known. That is more honest for a first taxonomy than
sampling a live model and guessing why it failed.

You will:

1. Skim a sample and **open-code** (write a short note on what went wrong, in your words).
2. Collapse those notes into an **axial taxonomy** — a short list of categories with
   definitions, plus a priority order (harm first, then frequency).
3. Annotate all 100 traces in the local UI (`python annotate.py`).
4. Compare your coding to the expert taxonomy in `data/expert_taxonomy.json`. If your
   ids differ, fill `starter/mapping.json` (your id → expert id).

The expert scheme is one good axial coding of this corpus, not the only possible one.
A different set of names is fine if you can map it and still agree on the same traces.

## Run it

```bash
python annotate.py                  # http://127.0.0.1:8760  — local only, no key
# edit starter/taxonomy.json as you go (refresh the UI to reload categories)
# keyboard: J/K to move, S to save, 1–9 to pick a category
python check.py                     # grades YOUR taxonomy + annotations
LAB_TARGET=solution python check.py
python check.py --ci                # setup + tests + the reference coding, $0
```

Nothing in this lab calls a model. Recorded mode is unused. The annotation server binds to
127.0.0.1 and never sends a trace anywhere.

## How it is graded

- You annotated all 100 traces with a primary category.
- Your taxonomy has at least five failure categories (plus `ok`), each with a definition of
  at least 40 characters, and a `priority` list.
- Every category id you used is either an expert id or listed in `mapping.json`.
- Agreement with the expert primary: **Cohen's kappa ≥ 0.55** or **accuracy ≥ 0.75**.

The expert categories (use them, rename them, or replace them and map):

`ok`, `hallucinated_fact`, `wrong_or_missing_tool`, `policy_error`, `pii_leak`,
`ignored_tool_error`, `wrong_write`, `handoff_failure`.

Priority in the expert coding, harm then frequency: `wrong_write`, `pii_leak`,
`policy_error`, `hallucinated_fact`, `ignored_tool_error`, `wrong_or_missing_tool`,
`handoff_failure`.

## What's in this folder

| Path | Role |
|---|---|
| `data/traces_c1.jsonl` | the 100 traces (40 correct, 60 failures) |
| `data/expert_labels_c1.jsonl`, `data/expert_taxonomy.json` | the expert coding, used by the harness |
| `data/make_corpus.py` | how the traces were built (no model). `python data/make_corpus.py` regenerates the 100. |
| `annotate.py`, `ui/index.html` | the local annotation UI |
| `starter/taxonomy.json`, `starter/annotations.json`, `starter/mapping.json` | your work |
| `solution/` | a completed coding that uses the expert scheme (kappa 1.0) |
| `review.py`, `corpus.py`, `check.py` | agreement and the harness |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces |

The larger 420-trace pool used in C2 is not in this folder; this lab stays small enough to
copy out on its own.

## Sources

- Open / axial coding as used in qualitative analysis (grounded theory): open codes are
  short notes in the annotator's language; axial codes are the collapsed, defined categories.
- Cohen's kappa as a chance-corrected agreement score between two nominal codings of the
  same items.
- The traces follow the OpenTelemetry GenAI span names from D1 (`invoke_agent`, `chat`,
  `execute_tool`, and a nested billing handoff).
