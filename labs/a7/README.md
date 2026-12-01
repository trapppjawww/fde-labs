# a7 · Multi-agent systems: measure a single agent against orchestrator plus sub-agents (module A7)

A team of sub-agents is not automatically better. This lab is how you **know when parallel sub-agents earn their token cost**, how you **orchestrate with handoffs and filesystem artifacts** instead of a game of telephone, and how you **write a one-page decision memo** backed by quality, cost and latency numbers. Frameworks come after you have built the same ideas from scratch.

You get a fictional three-slice research brief. The lab already ships a **single-agent** baseline. You write an **orchestrator plus sub-agents**. A naive starter fans out one unfocused sub-agent per document and returns chat abstracts (the host compresses those: gold names and figures are dropped). The official chaos is a deterministic **lab clock**, not a hosted API and not wall time on this box.

The graded path is local and **$0**. Every company, person, email and figure is fictional: reserved `.example` domains, 555-010 numbers, a `FICTIONAL DATA` notice.

| | |
|---|---|
| Version | `a7-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The archive, the stub and the lab clock all run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. the reference team vs the official single agent vs naive telephone ($0)
python run.py                          # 2. YOUR policy (starts as the naive one): quality is 0/3
$EDITOR starter/policy.py starter/report.py   # 3. focused delegates, one parallel batch, artifacts, a decision memo
python -m unittest discover -s tests -t tests
python agent.py --show                 # 4. optional: a model reads the memo (recorded)
python check.py
```

`run.py` always runs **three** paths on the same brief: the official single agent, the lab's naive telephone fan-out, and the policy in `starter/` (or `solution/` with `--target solution`). It writes `runs/results.json` and a one-page HTML decision memo.

Lab tokens are **four characters, rounded up**. Latency is **lab-ms**: one lab-ms per lab token on a call; a parallel batch uses the **max**, not the sum. The memo has to say that lab-ms are not hosted-API latency and not wall time measured on the box.

## What "a good team" means here

| Idea | In this lab |
|---|---|
| When to fan out | Independent slices plus a latency need. A one-question lookup does not earn the token premium. |
| Token economics | Anthropic has reported ~15× chat tokens for a multi-agent research system. This lab reports **its own measured multiplier** (practice: 1.11×). Use that figure in the memo, not the headline. |
| Delegation and effort | A focused question and deep effort (search then read). Light effort stops at teasers, which do not leak answers. |
| Artifacts, not telephone | Sub-agents write `artifacts/{id}.md`. The orchestrator reads the file. Chat handoffs are compressed. |
| Frameworks later | LangGraph (graph and state), OpenAI Agents SDK (agents and handoffs), Claude Agent SDK (agent session). Read them after this lab. |

The practice set (Project Copper Hare at Bramble Civic Workshop), after a correct team policy, is **3/3 quality, 1698 lab tokens, 635 lab-ms**, with three artifacts in one parallel batch. The official single agent also gets **3/3**, in **1536 lab tokens and 1536 lab-ms**. The naive telephone fan-out is **0/3**.

## Assessment

`python check.py` grades `starter/`:

- the tests in `tests/` (teasers do not leak, telephone drops gold facts, naive loses, your team matches gold);
- a **one-page decision memo** (`runs/report.html`): quality, lab tokens, lab-ms, single vs orchestrator vs telephone, a recommendation, and the trade-off you accepted;
- the **sealed holdout** in `data/holdout/` (same tools, different project; don't tune to it);
- fictional data only.

## Reference results

Practice: team 3/3 in 1698 lab tokens, 635 lab-ms; single 3/3 in 1536 lab tokens, 1536 lab-ms (1.11× tokens, lower lab-ms); naive 0/3 in 249 lab tokens. Holdout (Project Glass Fen at Red Kettle Foundry): team 3/3 in 1680, 631 lab-ms; single 3/3 in 1520, 1520 lab-ms; naive 0/3 in 244. Starter: serial telephone, JSON "report". Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 (`TEAM`, `ARTIFACTS`).

## Files

- `runtime/` — archive, stub, lab clock, workspace, host, official single-agent baseline.
- `data/practice/` — Copper Hare brief, archive, gold results.
- `data/holdout/` — sealed Glass Fen set.
- `starter/policy.py` — your team policy (`run(host, task)`).
- `solution/` — the reference orchestrator and an HTML decision memo.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module A7](https://github.com/trapppjawww/fde-learn) on the course site.
