# a2 · Tool design: the agent-computer interface (modules A2 and L.5)

A sales team's CRM agent has a deliberately bad 15-tool set (`bad_tools.py`): one wrapper per API
endpoint, vague names, internal IDs, free-text stages, typed-in relative dates, full-record dumps,
pages with no "next", and errors like `Error 17`. You consolidate and rewrite it into a few
workflow-shaped tools, then measure tool-call correctness before and after on the same model.

| | |
|---|---|
| Version | `a2-v1` |
| Last verified | 2026-12-01, local run, a from-scratch devcontainer rebuild, and GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h (+30 min for L.5) |
| Cost | $0 recorded or local. Live: 24 tasks x 2 tool sets is about 70 calls and 120K input tokens (measured on qwen2.5:3b): about $0.01-0.02 on gpt-6-luna at low effort, depending on its reasoning tokens. Check yours with `scripts/measured_cost.py` |

## Steps

```bash
cp .env.example .env
python eval.py --target solution --tasks dev --show   # 1. bad set vs the reference rewrite, replayed ($0)
python -m unittest tests.test_tools_contract          # 2. the design contract your tools must meet
$EDITOR starter/tools.py                              # 3. write your tool set (one tool is done as an example)
$EDITOR starter/tool_review.md                        #    what happened to each of the 15 bad tools, and why
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py --tasks dev --show   # 4. iterate on the dev tasks
LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py --tasks holdout      # 5. the graded held-out run
python check.py
```

Your tools need a live or local model, because recordings exist only for the bad set and the
reference tools. The $0 route is Ollama (module L.7) or an OpenRouter `:free` model (module L.3).
For Ollama, start the server with `OLLAMA_CONTEXT_LENGTH=8192`: the default 4,096-token window can
silently cut long tool loops. Every tool set runs through the same loop (`agent.py`): same system
prompt, temperature 0, at most 8 steps, native tool calling through labkit.

## Assessment

On the held-out suite (`data/tasks_holdout.jsonl`, 12 tasks), your tools must reach **at least 50%
success and beat the bad set by at least 30 points**, measured on the same model in the same run,
with no tool crashes. The suite sits in the repo because the course is self-hosted, so treat it as
sealed: iterate on the 12 dev tasks and run the held-out suite when you think you're done. A task
passes only if the final CRM state is right (the right deal moved, the note and task created with
the right date, nothing changed on a read-only question) and the answer states the facts asked for.

## Reference (recorded, qwen2.5:3b on an 8-core CPU, no GPU, $0)

| suite | tool set | tools | definition tokens | success | calls/task | errored calls | input tokens/task |
|---|---|---|---|---|---|---|---|
| dev | bad | 15 | 662 | 8.3% | 1.83 | 68.2% | 2,753 |
| dev | reference | 6 | 1,028 | 83.3% | 1.08 | 15.4% | 2,579 |
| held-out | bad | 15 | 662 | 0.0% | 1.58 | 63.2% | 2,219 |
| held-out | reference | 6 | 1,028 | 66.7% | 1.00 | 16.7% | 2,445 |

The reference definitions are longer than the bad ones: good descriptions cost tokens on every call.
They pay for themselves in fewer failed calls and shorter results. With the bad set the 3B model
guessed emails, typed `won` as a stage and stored "1 week from today" as a due date. Its remaining
misses with the reference are model mistakes the tools reported clearly (a company passed as a job
title, a task assigned to the wrong rep) but the model didn't retry. Hosted models score higher on
both sets; run them and see whether the gap shrinks.

## What changed and why (the reference)

| Principle | Bad set | Reference |
|---|---|---|
| Workflows, not endpoints | 15 tools, several doing the same job | 6 tools, one per job: find people, account overview, find deals, change stage, add note, create task |
| Names the model can use | `get`, `getCompany`, `contact_lookup_v2` | `crm_find_contacts`, `crm_get_account`, ... |
| Accept what people say | internal ids (`cid`, `uid`) | names, domains, `me`; ids optional |
| Poka-yoke arguments | free-text stage, numeric type codes, raw date text | enums; dates as YYYY-MM-DD or a few phrases the tool resolves; "next friday" is refused as ambiguous |
| High-signal results | full JSON dumps, pages of 4 with no total | one line per record, totals over all matches, a limit and a "how to narrow" hint |
| Actionable errors | `Error 17`, `ERR_NOT_FOUND` | what was wrong and what to call next ("'Initech' is a company: pass it as company='Initech'") |

## L.5 · Rebuild this lab's container from scratch

The lab ships a pinned devcontainer (`.devcontainer/`): a Python 3.12 image pinned by digest, plus
gitleaks and pre-commit at fixed versions with a checksum check. To pass L.5, rebuild it from
scratch and run the harness inside:

- **Codespaces** (free quota, no card needed): on your private copy, *Code > Codespaces > Create
  codespace*. Then Command Palette > *Codespaces: Rebuild Container* > **Full Rebuild**. In the
  terminal: `python l5_container.py`.
- **Local** (Docker + the devcontainer CLI, `npm i -g @devcontainers/cli`):
  ```bash
  devcontainer up --workspace-folder . --remove-existing-container
  devcontainer exec --workspace-folder . python l5_container.py
  ```

`l5_container.py` checks it's inside the lab container, that setup ran there, the pinned Python /
gitleaks / pre-commit versions, and that `python check.py --ci` passes. It writes
`runs/l5-container.json`, which `check.py` reads (`runs/` is gitignored: to finish the lab on
another machine, `git add -f runs/l5-container.json` and commit it; it holds no secrets). Stop or
delete the codespace when you're done.

## Files

| File | What it is |
|---|---|
| `bad_tools.py` | the 15-tool set you start from (works, but badly) |
| `starter/tools.py`, `starter/tool_review.md` | your work |
| `solution/` | the reference rewrite and review; read after you've tried |
| `crm.py`, `data/crm.json` | the fictional CRM (8 companies, 18 contacts, 16 deals) and lookup helpers |
| `agent.py`, `eval.py` | the shared tool loop, grader and before/after table |
| `data/tasks_dev.jsonl`, `data/tasks_holdout.jsonl` | 12 dev tasks, 12 held-out tasks |
| `l5_container.py` | the L.5 container check |
| `fixtures/qwen2.5-3b/` | real local runs for recorded mode |
