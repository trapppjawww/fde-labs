# a6 · Memory, state and durability: resume mid-task without duplicate side effects (module A6)

An agent that only keeps **working memory** will, after a crash, replay every notice it already sent. This lab is how you **separate working memory, long-term memory and business state**, treat the agent as a **stateless reducer**, and **launch, pause and resume** from a durable checkpoint so a chaos test of process kills still finishes **idempotently**.

You get a fictional notice desk and a five-ticket queue. Each ticket is three steps: resolve the channel, post a ledger line, send the notice. The runner **kills the process mid-task** (seven times on the official schedule, then lets it finish). Working memory is gone. Whatever you persisted is all you have.

The graded path is local and **$0**. Every company, person, email and figure is fictional: reserved `.example` domains, 555-010 numbers, a `FICTIONAL DATA` notice. Long-term memory has the usual failure modes — stale, missing, and conflicting rows. Official ticket instructions beat memory.

| | |
|---|---|
| Version | `a6-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The desk, the store and the chaos runner all run locally. The optional agent step replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution        # 1. the reference: durable checkpoint vs naive working memory ($0)
python run.py                          # 2. YOUR policy (starts as the naive one): watch notices duplicate
$EDITOR starter/policy.py starter/report.py   # 3. launch / pause / resume, a unified snapshot, stable-id outbox
python -m unittest discover -s tests -t tests
python agent.py --show                 # 4. optional: a model reads the comparison write-up (recorded)
python check.py
```

`run.py` always runs **both** policies on the same desk and the same kill schedule: the lab's naive baseline, and the policy in `starter/` (or `solution/` with `--target solution`). It writes `runs/results.json` and a stakeholder HTML comparison.

## What "good memory" means here

| Idea | In this lab |
|---|---|
| Working memory | In-process scratch. The chaos runner discards it on every kill. |
| Long-term memory | A preference store. Stale, missing and conflicting rows are expected. It is a hint, not business truth. |
| Business state | Ticket status and the ledger. This is what actually happened. |
| Unified snapshot | `pause()` writes the execution checkpoint, business state and a stable-id outbox together. |
| Stateless reducer | `step()` is `(state) -> state'`. `resume()` rebuilds the agent from the snapshot. |
| Idempotent completion | Each ledger line and each notice is applied once, even after seven kills. |

Channel rules (also in the practice brief): official `channel` wins; else the newest long-term memory row for that customer; else the desk default (`hold`).

The practice set (Cedar Desk at Pewter & Twine), after a correct policy, is **5/5 tickets correct, 0 duplicate notices, 7 chaos kills, idempotent**. The naive policy finishes the last life but has already posted 34 extra notices and follows stale memory.

## Assessment

`python check.py` grades `starter/`:

- the tests in `tests/` (channel rules, naive loses the chaos test, your policy matches gold);
- a **comparison write-up** (`runs/report.html`): working memory vs long-term memory vs business state, checkpoint, pause/resume, the reducer, chaos, idempotent completion, and the trade-offs;
- the **sealed holdout** in `data/holdout/` (same kill schedule and tools, different desk; don't tune to it);
- fictional data only.

## Reference results

Practice: durable 5/5 correct, 0 duplicate notices, 7 kills, idempotent; naive 0/5 correct, 34 duplicate notices. Holdout (Quay Desk at Saltglen Logistics): durable 5/5, 0 dupes, 7 kills, idempotent; naive 0/5, 34 dupes. Starter: in-memory only, JSON "report". Optional agent recorded on Ollama `qwen2.5:3b` (local, $0): 2/2 (`DURABLE`, `OFFICIAL`).

## Files

- `runtime/` — channel rule, atomic snapshot store, non-idempotent world, chaos runner.
- `data/practice/` — Cedar Desk brief, tickets, long-term memory, gold results.
- `data/holdout/` — sealed Quay Desk set.
- `starter/policy.py` — your policy (`launch`, `pause`, `resume`, `open`, `step`, `done`).
- `solution/` — the reference reducer and an HTML comparison write-up.
- [NOTICE.md](NOTICE.md) — fictional-data policy.

See also [module A6](https://github.com/trapppjawww/fde-learn) on the course site.
