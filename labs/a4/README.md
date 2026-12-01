# a4 · Context engineering: a long-horizon task under a token budget (module A4)

The context window is a **finite attention budget**, not a junk drawer. You get a fictional office archive and a six-checkpoint timeline to reconstruct (who signed, how much, which vendor, when it slipped, why, and what happens next). A naive policy **preloads every document** and appends every tool body; it runs out of budget and misses later checkpoints. Your job is to **beat that baseline under the same 9000 lab-token cap** with just-in-time search, a short stable system prompt, structured notes, and compaction.

The graded path is local and **$0**. A deterministic stub model can only use facts that are visible in the prompt you assembled — teasers deliberately do not leak the answers. Every memo, email and figure is fictional: reserved `.example` domains, 555-010 numbers, a `FICTIONAL DATA` notice.

| | |
|---|---|
| Version | `a4-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The stub, the archive and the lab-token counter all run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. the reference: JIT + notes + compaction vs naive preload ($0)
python run.py                          # 2. YOUR policy (starts as the naive one): watch later checkpoints fail
$EDITOR starter/policy.py starter/report.py   # 3. a short stable system prompt, notes, compact raw bodies
python -m unittest discover -s tests -t tests
python agent.py --show                 # 4. optional: a model reads the comparison write-up (recorded)
python check.py
```

`run.py` always runs **both** policies on the same archive and budget: the lab's naive baseline, and the policy in `starter/` (or `solution/` with `--target solution`). It writes `runs/results.json` and a stakeholder HTML comparison.

Lab tokens are **four characters, rounded up** (`tokens.py`). The same counter enforces the budget and appears in the report. This is not a vendor tokenizer; it is the unit the lab grades.

## What "good context" means here

| Idea | In this lab |
|---|---|
| Attention budget | 9000 lab tokens for the whole six-checkpoint run. Going over stops the task. |
| System prompt altitude | A short, stable system prefix (cache-friendly, append-only). Do not stuff a changing catalog into it. |
| Just-in-time retrieval | `search` returns teasers only; `read` opens one body. Do not preload the archive. |
| Compaction and notes | Distill a read into a fact + source id, then drop the raw body from later prompts. |
| Keep errors | A failed read belongs in the notes so the agent can recover. |
| Official over draft | A signed memo beats a draft figure or a hallway rumor. |

The practice set (Project Lantern), after a correct policy, is **6/6 checkpoints in 7195 lab tokens**. The naive preload gets 2/6 and exhausts the budget. The sealed holdout (Harbor Watch) is 6/6 in 6253 vs naive 3/6 over budget.

## Assessment

`python check.py` grades `starter/`:

- the tests in `tests/` (tokenizer, teasers do not leak answers, naive loses, your policy matches gold);
- a **comparison write-up** (`runs/report.html`): attention budget, naive vs compaction plus notes, lab tokens, cache-friendly prefix, just-in-time retrieval, and the trade-offs;
- the **sealed holdout** in `data/holdout/` (same budget and tools, different archive; don't tune to it);
- fictional data only.

## Reference results

Practice: budgeted 6/6 in 7195 lab tokens; naive 2/6, over budget. Holdout: budgeted 6/6 in 6253; naive 3/6, over budget. Starter: preloads the archive, JSON "report". Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 (`BUDGETED`, `KEEP ERRORS`).

## Files

- `runtime/` — archive tools, deterministic stub, budgeted runner.
- `data/practice/` — Project Lantern brief, archive, task, gold results.
- `data/holdout/` — sealed Harbor Watch set.
- `starter/policy.py` — your context policy (`prepare`, `after`, `observe`).
- `solution/` — the reference policy and an HTML comparison write-up.
- `tokens.py` — the lab-token counter.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module A4](https://github.com/trapppjawww/fde-learn) on the course site.
