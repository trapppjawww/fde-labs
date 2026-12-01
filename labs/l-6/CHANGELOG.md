# l-6 changelog

Last verified: 2026-12-01, locally (mock provider + recorded mode; Python 3.13). GitHub Actions run pending (CI workflow not pushed yet).

## l-6-v1 — 2026-12-01
- `starter/guard.py`: step limit and dollar limit with a pre-flight worst-case check (tests are the contract).
- `loop_agent.py`: a deliberately looping agent; `mock_provider.py` bills at gpt-6.1-terra rates and returns
  OpenAI's `429 project_spend_limit_exceeded` after a $0.01 project limit, noticing only after the spend, like
  real providers (the unguarded run overshoots to about $0.011).
- Real-model loop recorded on Ollama `qwen2.5:3b`: it kept calling the tool; the guard's dollar line stopped it
  at step 4 because real token counts run above the chars/4 estimate.
- Assessment: kill-switch run passes and your cost estimate is within 25% of measured.
