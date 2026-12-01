# d1 changelog

Last verified: 2026-12-01, locally (recorded mode; Python 3.13; gitleaks 8.30.1). Also verified on GitHub Actions 2026-12-01 in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## d1-v1 — 2026-12-01
- First release: modules D1 (observability) and L.8 (observability setup).
- `otel.py`: a standard-library tracer that emits OpenTelemetry GenAI-convention spans and exports JSON plus OTLP/HTTP JSON.
- `agent.py`: a returns agent that can hand billing questions to a billing sub-agent (so traces have a nested `invoke_agent`).
- `starter/instrument.py`, `redact.py`, `sample.py`, `diagnose.py`: your work. The reference writes `invoke_agent`, `chat` and `execute_tool` spans, redacts emails and phone numbers, and compares p95 duration per span name.
- Assessment: instrumentation tests, a practice incident (`lookup_order` ~134× slower), a sealed incident (`lookup_invoice` inside the billing sub-agent ~212× slower), a root-cause note, and an L.8 OTLP export to a local collector.
- Agent step recorded on Ollama `qwen2.5:3b` (local, $0): 6 tasks, 32 spans, PII present in the raw recordings (what the model saw) and absent from the exported traces.
- L.8: `l8_export.py` and `collector.py`. Langfuse Cloud Hobby and self-hosted Phoenix are documented, not required.
