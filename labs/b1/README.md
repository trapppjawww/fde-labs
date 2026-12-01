# b1 · The agent loop, unrolled: a mini coding harness (module B1)

A coding agent is a loop: prompt, inference, tool call, append the result, repeat. This lab is how you **write that loop yourself**, with **read, write, edit and a workspace-only toy bash**, and how you **stop it** on a final answer, max turns, a lab-token budget, or an error. A UI can render the stream of events the loop emits.

You get a fictional project repo and ten scripted tasks. A deterministic stub issues the next tool call only when the previous result is visible in the messages. If your harness does not append a formatted tool result, the stub stalls and a safety cap fires. The starter demonstrates that failure. The official tools never leave the lab workspace and never open a network socket.

The graded path is local and **$0**. Every company, person, email and file is fictional: reserved `.example` domains, 555-010 numbers, a `FICTIONAL DATA` notice.

| | |
|---|---|
| Version | `b1-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The repo, the stub and the toy bash all run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. the reference loop on the ten practice tasks ($0)
python run.py                          # 2. YOUR harness (starts broken): 0/10
$EDITOR starter/harness.py starter/report.py   # 3. append, stream, stop conditions, a short write-up
python -m unittest discover -s tests
python agent.py --show                 # 4. optional: a model reads the write-up (recorded)
python check.py
```

`run.py` copies the fictional repo for each task, runs your harness against the stub, and writes `runs/results.json` plus an HTML write-up. Lab tokens are **four characters, rounded up**. The official runner also applies a safety cap of 40 model calls so a missing `max_turns` cannot hang CI; the cap is not a substitute for stop conditions in your loop.

The reference loop is about 120 lines. Together with the workspace and the four tools it is about 300 lines — a mini coding harness, not a framework.

## What the loop has to get right

| Idea | In this lab |
|---|---|
| Anatomy | Prompt, inference, tool call, append, repeat. The official format is `[tool:name path=...]\nstatus=ok\n...\n[/tool]`. |
| Tool results | The stub looks for that opening marker. A raw file body, or a result you threw away, does not count. |
| Streaming | Emit events a UI could render: `text`, `tool`, `tool_result`, `final`, `stop`. |
| Stop conditions | Final answer, max turns, a lab-token budget, or an error. Handle a missing file without crashing. |
| Bash | A toy shell (`ls`, `cat`, `mkdir`, `cp`, `mv`, `rm`, `wc`, `head`, `pwd`, `echo`) confined to the workspace. No pipes, no host shell, no network. B2 adds permissions on top. |

The practice set (Marigold Clerk at the fictional firm Hearth & Ledger), after a correct harness, is **10/10 in 1242 lab tokens, 22 turns**. The starter is **0/10**: it runs tools but does not append results, so nine tasks hit the safety cap, and the no-tool task has no stream events.

## Assessment

`python check.py` grades `starter/`:

- the tests in `tests/` (paths stay in the workspace, the reference appends and stops, your harness is scored);
- a **short loop write-up** (`runs/report.html`): the ten tasks in a table, append, stream, max turns, budget, and lab tokens;
- the **sealed holdout** in `data/holdout/` (same tools, a different fictional project; don't tune to it);
- fictional data only.

## Reference results

Practice: reference 10/10 in 1242 lab tokens, 22 turns; starter 0/10. Holdout (Wren Invoice at Cinder Post Workshop): reference 10/10 in 1243 lab tokens, 22 turns. Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 (`APPEND`, `STOPS`).

## Files

- `runtime/` — workspace, tools, stub, task runner and a safety cap.
- `data/practice/` — Marigold Clerk repo, ten scripted tasks, gold results.
- `data/holdout/` — sealed Wren Invoice set.
- `starter/harness.py` — your loop (`run_harness(...)`).
- `solution/` — the reference loop and an HTML write-up.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module B1](https://github.com/trapppjawww/fde-learn) on the course site.
