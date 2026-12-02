# c4 · Agent-specific evaluation: pass^1 against pass^4 (module C4)

A single lucky trial is not reliability. This lab is a **tau-bench-style returns desk** with a written policy, tools, and **simulated users**. You measure **final state, trajectory and tool-call correctness**, then report **pass^1 against pass^4** (and pass@4), with **cost and latency** as first-class metrics.

The official runner runs **four trials** of each task. A trial passes only when the desk ends in the right state, the tool trace does not violate policy, and the writes were well-formed (lookup first, real order ids). The graded path is local and **$0**. Every firm, person and order is fictional: reserved `.example` domains, 555-010 numbers, a `FICTIONAL DATA` notice.

| | |
|---|---|
| Version | `c4-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The stub, the desk and the simulated users run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. reference policy, pass^1 vs pass^4 ($0)
python run.py                          # 2. YOUR policy (starts as a helpful refunder)
$EDITOR starter/policy.py starter/report.py
python -m unittest discover -s tests
python agent.py --show
python check.py
```

`pass^k` is the chance that **all** k trials succeed. `pass@k` is the chance that **at least one** does. A flaky policy can look fine on pass^1 or pass@4 and still have pass^4 near zero.

Read the shop policy with `get_policy`. Do not hard-code the window or the worn rule — the sealed holdout uses different ones.

## Reference results

Practice (Nettle Returns at Hearth & Twine Outfitters): reference **6/6 tasks, pass^1 = 1.000, pass@4 = 1.000, pass^4 = 1.000, 7634 lab tokens, 7634 lab-ms, 100 turns**. Starter: **pass^1 = 0.250, pass@4 = 0.333, pass^4 = 0.167** (only the easy in-window refund is reliable). Holdout (Lichen Returns at Quay Wool Co-op): reference **6/6, pass^1 = 1.000, pass^4 = 1.000, 7622 lab tokens, 7622 lab-ms, 100 turns**. Optional write-up-reading agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2. Hosted `:free` reference on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): 2/2 on the same two write-up tasks, at the 512 output cap; local qwen gold is unchanged.

## Files

- `runtime/` — shop world, tools, simulated user, pass@k / pass^k metrics, official loop.
- `data/practice/` — Nettle Returns desk, four trials of six tasks, gold.
- `data/holdout/` — sealed Lichen Returns desk (14-day window, worn items denied, last-name check).
- `starter/policy.py` — `system_prompt()` and `decide(...)`.
- `solution/` — policy-following reference and an HTML reliability report.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module C4](https://github.com/trapppjawww/fde-learn) on the course site.
