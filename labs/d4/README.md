# d4 · Cost and latency engineering (module D4)

The current support agent always bills **gpt-6.1-terra**, never caches a repeat, and
calls tools one after another. It scores 24/24 on the practice set — and it is more
expensive and slower than it needs to be. You cut the **priced** cost by at least 50%
with **no drop in eval score**, and you prove it in a before-and-after report.

The graded path is local and **$0**. "Cheap" and "expensive" are deterministic completers.
Token counts use the lab's chars/4 envelope; USD costs come from this lab's `pricing.json`
(the Research table, standard on-demand, checked 2026-12-01). Wall times are **measured
on this box** (tool lookups sleep 80 ms to stand in for I/O). They are not a hosted-API
latency.

| | |
|---|---|
| Version | `d4-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The bench never calls a hosted model. The optional agent replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python bench.py --target solution     # 1. the reference: ≥50% cost cut, 24/24, report at runs/report.html
python alarm_drill.py --target solution
$EDITOR starter/cache.py starter/router.py starter/budget_alarm.py starter/pipeline.py starter/report.py
python bench.py                       # 3. YOUR pipeline vs the naive baseline
python check.py                       # practice + sealed holdout + report review + the alarm
```

`python check.py --ci` is what CI runs against the reference (`solution/`), still $0.

## What you are building

Four levers, used together:

1. **Token accounting.** Every model call is billed with `labkit.pricing.estimate_cost` and
   the rates in `pricing.json`. `gpt-6-luna` is $0.10 / $0.50 per 1M input/output tokens;
   `gpt-6.1-terra` is $1.00 / $5.00. The long-context "above" tier (luna/terra: 272,000 input
   tokens) applies to the **whole** request when the prompt is strictly longer than that.
   Hidden reasoning tokens, when a provider reports them, are billed as output; this lab's
   deterministic completers have none.
2. **Cache and cascade.** An exact-match response cache makes a repeat question $0 (the
   model is not called). `pricing.json` does not list a cached-input rate, so this lab does
   not invent one. A router sends policy-sensitive questions to terra and everything else
   to luna; a second look escalates if luna still rubber-stamps a refund.
3. **Parallel tools and streaming.** Independent lookups (order + policy) can run at the
   same time. `stream.py` shows time-to-first-byte vs total time; any ttfb you measure
   there is measured on this box.
4. **Budgets and a runaway-loop alarm.** `RequestBudget` stops a planted looping agent at
   the step limit, in your code, before a provider spend limit would have to.

The starter is the naive path: always terra, no cache, serial tools, a budget that never
trips, and a report that dumps raw JSON. That is the failure the harness is there to catch.

Using only luna will cut cost and **drop** the score on the hard refund cases. Caching
alone will not reach 50%. You need the cascade and the cache together, and you must not
give back any of the 24/24.

## Assessment

`check.py` (and `check.py --ci` against the reference) requires:

- the unit tests (pricing.json accounting, cheap vs expensive quality, cache, router, budget, stream, parallel tools)
- **practice (24):** cost cut at least 50% from `pricing.json` figures, pass rate at least the baseline's 24/24, wall time improved and labeled as measured on this box
- **sealed holdout (12):** the same cost and quality bar on a set you should not tune against
- a stakeholder HTML report that cites `pricing.json`, the 2026-12-01 rates, luna and terra, $0 actual spend, and "measured on this box"
- the runaway loop stops at 4 steps

## Reference results

Local run, 2026-12-01, $0:

- Practice: cost cut 52.8% ($0.004652 → $0.002195, pricing.json), 24/24 → 24/24, wall 2655 → 1857 ms (measured on this box; tool waits are simulated; no hosted API was called).
- Holdout: cost cut 53.4% ($0.002192 → $0.001022, pricing.json), 12/12 → 12/12.
- Starter: 0% cost cut, 24/24, report is raw JSON, alarm does not trip.
- Optional recorded agent on Ollama `qwen2.5:3b`: 2/2 (SHIP / DO NOT SHIP).

## Files

| Path | What |
|---|---|
| `pricing.json` | Research rates (2026-12-01). Do not invent prices. |
| `data/catalog.json` | Orders, policies, FAQs. `today` is 2026-12-01. |
| `data/tasks.json` | Practice set (24). |
| `data/holdout.json` | Sealed set (12), graded by `check.py`. |
| `baseline.py` | Naive "before" pipeline. |
| `models.py` | Deterministic luna/terra completers. |
| `starter/` | Your cache, router, budget, pipeline, report. |
| `solution/` | Reference. CI runs this. |
| `bench.py` | Before-and-after run; writes `runs/report.html`. |
| `alarm_drill.py` | Planted runaway loop. |
| `agent.py` | Optional: read a report, say SHIP or DO NOT SHIP. |
| `check.py` | The harness. |

## Optional agent

```bash
python agent.py --target solution          # recorded fixtures, $0
# or, to re-record on a local model:
# LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \
#     python agent.py --target solution
```
