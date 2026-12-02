# b4 · Long-running agents: five sessions and hidden end-to-end tests (module B4)

A harness that one-shots a feature list will mark work done that is not done. This lab is how you **make progress across five context windows**, how you **keep a feature list in JSON marked failing until it is verified**, and how **hidden end-to-end tests**, not those flags, decide what actually passes.

An official initializer leaves a skeleton app, `FEATURES.json` (all failing) and `PROGRESS.md`. You write the coding policy. Each session starts with a fresh model context, so the agent has to get up to speed from files. A local Node **toy browser** (no Playwright cloud, no hosted automation, $0) runs the hidden suite. The graded path is **$0**. Every firm and file is fictional.

| | |
|---|---|
| Version | `b4-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The stub and the toy browser run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. five sessions + hidden e2e ($0)
python run.py                          # 2. YOUR policy (starts as a one-shot): hidden e2e 0/5
$EDITOR starter/policy.py starter/report.py
python -m unittest discover -s tests
python agent.py --show
python check.py
```

Mark a feature passing only when `verify` succeeds for that feature. Write a checkpoint after each session. Do not mark the whole list passing in session 1.

## Reference results

Practice (Lantern Board at Moss & Wick): reference **5/5 hidden e2e in 5 sessions, 2843 lab tokens, 45 turns**, not a one-shot. Starter: **0/5**, one-shot in session 1. Holdout (Ribbon Board at Pale Cinder Shop): reference **5/5 in 5 sessions, 2843 lab tokens, 45 turns**. Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2. Hosted `:free` reference on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): 2/2 on the same two write-up tasks, at the 512 output cap; local qwen gold is unchanged (`FIVE`, `VERIFY`).

## Files

- `runtime/` — tools, official loop, local toy browser (`browser.mjs`), hidden e2e.
- `data/practice/` — Lantern Board skeleton, five session scripts, gold.
- `data/holdout/` — sealed Ribbon Board set.
- `starter/policy.py` — `run_session(...)`.
- `solution/` — one feature per session, verify, HTML write-up.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module B4](https://github.com/trapppjawww/fde-learn) on the course site.
