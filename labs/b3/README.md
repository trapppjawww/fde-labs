# b3 · Context management inside harnesses (module B3)

A loop that never forgets will blow a budget; a loop that forgets the wrong thing will drop a fact. This lab is how you **compact a transcript without breaking prompt-cache hits**, how you **keep project memory (AGENTS.md) and a skill catalog in a stable prefix**, and how you **load skill bodies and sub-agent summaries on demand**.

The official runner always measures three policies on the same pack: an **uncompacted** baseline (stable prefix, can exhaust the budget), a **naive** rewrite that changes the system prompt every turn (cache hit rate 0), and **your** policy. The graded path is local and **$0**. Every firm, person and file is fictional: reserved `.example` domains, 555-010 numbers, a `FICTIONAL DATA` notice.

| | |
|---|---|
| Version | `b3-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The stub and cache meter run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. uncompacted vs naive vs the reference compact ($0)
python run.py                          # 2. YOUR policy (starts as the naive rewrite)
$EDITOR starter/policy.py starter/report.py
python -m unittest discover -s tests
python agent.py --show
python check.py
```

Lab tokens are **four characters, rounded up**. A cache **hit** is a turn whose system+tools prefix is byte-for-byte identical to the previous turn. The long task forces you to compact: the uncompacted baseline runs out of budget before it can answer the desk code.

## Reference results

Practice (Pewter Ledger at Bramble Wick Co.): reference **4/4 in 1584 lab tokens, turn hit rate 1.000**; uncompacted **3/4 in 2986** (long task hits the budget); naive **3/4 in 888, hit rate 0**. Holdout (Glass Fen Notes at Red Kiln Office): reference **4/4 in 1591, hit rate 1.000**; uncompacted **3/4 in 2993**; naive **3/4 in 891, hit rate 0**. Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2. Hosted `:free` reference on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): 2/2 on the same two write-up tasks, at the 512 output cap; local qwen gold is unchanged (`HITS`, `COMPACT`).

## Files

- `runtime/` — cache meter, tools (`read`, `load_skill`, `run_subagent`), official loop and uncompacted baseline.
- `data/practice/` — Pewter Ledger repo, tasks, gold.
- `data/holdout/` — sealed Glass Fen long-task suite.
- `starter/policy.py` — `system_prompt()` and `compact(...)`.
- `solution/` — stable prefix, threshold notes, HTML metrics report.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module B3](https://github.com/trapppjawww/fde-learn) on the course site.
