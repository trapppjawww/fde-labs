# b5 · Extending production harnesses: hooks, skills, headless CI (module B5)

Production harnesses (Claude Code, Codex, Cursor and friends) are customized with **hooks, skills, MCP-like resources, sub-agents**, and they can run **headless in CI**. This lab is how you **configure that kind of team harness** without logging into a vendor product, and how you **ship a feature to an unfamiliar fictional repo** as a PR a maintainer can review.

The repo is invented for the lab. It is **not a real open-source project**, and the agent does not open a pull request on GitHub. Hidden tests plus a PR rubric grade the result. The graded path is local and **$0**.

| | |
|---|---|
| Version | `b5-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The stub, hooks and hidden CI run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. headless run + rubric + hidden CI ($0)
python run.py                          # 2. YOUR config (starts with no hooks): secret leak, rubric fails
$EDITOR starter/policy.py starter/report.py
python -m unittest discover -s tests
python agent.py --show
python check.py
```

Install hooks that block secret-shaped tokens and require a test file in the PR. Keep the system prompt stable (skill catalog names only). Write a maintainer-style review.

## Reference results

Practice (Quill Meter at Harbor Quill Workshop, `--json`): reference **PR and hidden CI pass, 0 leaks, 536 lab tokens, 7 turns**. Starter: the feature may land, but a fictional desk token leaks and the rubric fails. Holdout (Ink Tally at Seaglass Press, `--lines`): reference **pass, 0 leaks, 511 lab tokens, 7 turns**. Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2. Hosted `:free` reference on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): 2/2 on the same two write-up tasks, at the 512 output cap; local qwen gold is unchanged (`HOOKS`, `TESTS`).

## Files

- `runtime/` — hooks, tools, official loop, hidden CI, PR rubric.
- `data/practice/` — fictional Quill Meter repo, task, gold.
- `data/holdout/` — sealed fictional Ink Tally set.
- `starter/policy.py` — `system_prompt()` and `hooks()`.
- `solution/` — reference hooks and a maintainer HTML review.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module B5](https://github.com/trapppjawww/fde-learn) on the course site.
