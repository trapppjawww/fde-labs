# d1 · Observability: traces you can debug from (modules D1 and L.8)

A returns agent looks up orders and policy, opens tickets, and hands billing questions to a
**billing sub-agent**. It works, but it is a black box: when something gets slow in production, you
cannot tell whether it was a tool, a model call, or the sub-agent. You add OpenTelemetry
GenAI-convention traces, keep emails and phone numbers out of the export, sample what you would
keep in production, and then find a planted latency regression **from traces alone**.

| | |
|---|---|
| Version | `d1-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h (+30–45 min for L.8) |
| Cost | $0. The diagnosis work never calls a model. Running the agent uses recorded replies, or Ollama ($0), or a live key (about 16 calls, well under $0.01) |

## Steps

```bash
cp .env.example .env
python debug.py --target solution                 # 1. the reference diagnosis of the practice incident ($0)
python -m unittest tests.test_otel tests.test_export
$EDITOR starter/instrument.py starter/redact.py starter/sample.py   # 2. instrument the agent
python run.py --show                              #    recorded model, $0; writes runs/traces.json
$EDITOR starter/diagnose.py                       # 3. compare data/baseline.json to data/incident.json
python debug.py                                   #    your diagnosis of the practice incident
$EDITOR starter/root_cause.md                     #    a short note: the span, the magnitude, what you'd check next
python l8_export.py                               # 4. L.8: post the traces to a local OTLP collector (no key)
python check.py                                   #    also grades the sealed incident
```

`python run.py --bug slow_order` (or `slow_invoice`, `slow_chat`) plants the same kind of
regression the incident dumps contain, so you can watch it in a trace tree of your own.

## What a good trace looks like

The OpenTelemetry GenAI conventions (status: **Development**, checked 2026-12-01) name the spans
after the operation, not after the model (model names are high-cardinality):

```
invoke_agent returns
  chat
  execute_tool lookup_order
  chat
  execute_tool ask_billing
    invoke_agent billing
      chat
      execute_tool lookup_invoice
      chat
  chat
```

Required attributes include `gen_ai.operation.name`, and then the obvious ones for each kind of
span: `gen_ai.agent.name`, `gen_ai.conversation.id`, `gen_ai.provider.name`, `gen_ai.request.model`,
`gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.tool.name`, `gen_ai.tool.call.id`.
Input messages, tool arguments and tool results are **opt-in** and often contain PII: write them
only after redacting. On a failure, set the span status to ERROR and `error.type`.

The backend in `store.py` returns emails (`dana.lee@initech.example`) and phone numbers
(`+1-555-010-1001`) on purpose. Exported traces must not contain them. The recorded fixtures in
`fixtures/` are the raw model calls (what the model actually saw) and do contain them; that is a
different store, and in production it would be access-controlled.

## Assessment

`python check.py` grades `starter/`:
- the tests in `tests/` (span names and attributes, a nested billing sub-agent, PII redaction,
  tail-based sampling, the practice diagnosis, an OTLP export);
- `starter/diagnose.py` on the **sealed** incident in `data/incident_holdout.json` (same fault
  type — one span name got much slower — a different place; don't tune to it);
- `starter/root_cause.md`: names a span, states a magnitude, and says what you would check next;
- L.8: `runs/l8-export.json` from a successful `python l8_export.py`.

The sealed incident is in the repo and labelled sealed, because an offline grader needs it.

## Reference results

- Practice incident (`data/incident.json`): `execute_tool lookup_order` p95 15.6 ms → 2083.2 ms (**134×**).
  The parent `invoke_agent returns` is slower too; the leaf is the cause.
- Sealed incident (`data/incident_holdout.json`): `execute_tool lookup_invoice` p95 12.3 ms → 2600.8 ms
  (**212×**), inside the billing sub-agent. Looking only at the root agent misses it.
- These two dumps were generated with the same span tree and controlled durations, so the
  comparison is unambiguous. They are not model recordings.
- The instrumented agent, recorded on Ollama `qwen2.5:3b` (local, $0): 6 tasks, 32 spans, a nested
  billing sub-agent on the invoice questions, PII absent from the export. These are local-model
  results only.

The docs-driven starter passes 39 of 46 tests (the tracer, the collector and labkit, which you
don't have to write) and none of the diagnosis or L.8 checks.

## L.8 · Send traces to a tool you control

`python l8_export.py` starts a local OTLP/HTTP JSON collector on 127.0.0.1, posts
`runs/traces.json` (or `data/incident.json` if you have not run the agent), and writes
`runs/l8-export.json`. That is enough to pass the lab at $0, with no account.

To look at the same export in a UI, pick one and rerun. Neither is required.

**Langfuse Cloud Hobby** is free, no credit card, 50,000 billable units a month, 30 days of data
access, 2 users (docs checked 2026-12-01). A unit is a trace, an observation (a span), or a score:
this lab's 24-trace incident dump is 24 traces + 144 spans = 168 units. Set `LANGFUSE_PUBLIC_KEY`,
`LANGFUSE_SECRET_KEY` and optionally `LANGFUSE_HOST` (default `https://cloud.langfuse.com`; also
`https://us.cloud.langfuse.com` and `https://jp.cloud.langfuse.com`). The script posts to
`/api/public/otel/v1/traces` with Basic auth and `x-langfuse-ingestion-version: 4`. Every span you
send is a unit, including HTTP client spans you didn't mean to export.

**Self-hosted Arize Phoenix** is free, with no usage limit. A local `docker run -p 6006:6006 -p 4317:4317
arizephoenix/phoenix` accepts OTLP/HTTP at `http://localhost:6006/v1/traces` (and gRPC on 4317).
No API key for a local instance. Set `PHOENIX_COLLECTOR_ENDPOINT=http://localhost:6006` and rerun
`python l8_export.py`. Pin the image tag in anything you leave running.

Or set `D1_OTLP_ENDPOINT` to any OTLP/HTTP JSON collector you already have. Do not put keys in
`.env.example`; they belong in the gitignored `.env`.

## Files

| File | What it is |
|---|---|
| `otel.py` | the stdlib tracer (given): spans, JSON export, OTLP/HTTP JSON |
| `agent.py`, `store.py` | the returns agent, the billing sub-agent, and the fake backend (with PII) |
| `starter/instrument.py`, `redact.py`, `sample.py`, `diagnose.py`, `root_cause.md` | your work |
| `solution/` | the reference; read after you've tried |
| `data/baseline.json`, `data/incident.json` | practice dumps (24 traces each) |
| `data/incident_holdout.json` | the sealed dump `check.py` grades |
| `data/make_traces.py` | how those dumps were built (no model) |
| `run.py`, `debug.py`, `l8_export.py`, `collector.py` | run the agent, compare dumps, export OTLP |
| `check.py`, `note.py` | the harness |
| `labkit/`, `scripts/`, `.devcontainer/` | shared course pieces |

## Sources

- OpenTelemetry GenAI semantic conventions (Development, moved to the `semantic-conventions-genai`
  repository): span names for `chat`, `execute_tool`, `invoke_agent` and `plan`; usage and provider
  attributes; input/output messages as opt-in.
- Langfuse Cloud pricing and billable units; OTLP ingest at `/api/public/otel/v1/traces`.
- Arize Phoenix self-hosting: OTLP/HTTP on port 6006 at `/v1/traces`, gRPC on 4317.
