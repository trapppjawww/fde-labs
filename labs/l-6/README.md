# l-6 · Budget guardrails in your code (module L.6)

Run a deliberately looping agent and show that **your** budget stops it before the provider's
spend limit does. Everything runs at $0: a local mock provider plays an OpenAI project with a
$0.01 hard limit, and a real-model run is recorded from Ollama.

| | |
|---|---|
| Version | `l-6-v2` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~45 min |
| Cost | $0 (mock provider, recorded or local). Live: one guarded run is under $0.005 on gpt-6.1-terra |

## Steps

```bash
cp .env.example .env
python loop_agent.py --no-guard   # 1. watch it run until the mock provider's spend limit, and overshoot it
python estimate.py                # 2. the facts; predict one guarded run's cost BEFORE running it
python estimate.py 0.004          #    save your prediction (your number, not this one)
$EDITOR starter/guard.py          # 3. step limit + dollar limit with a pre-flight worst-case check
python loop_agent.py              # 4. your guard should stop it at the step limit
python loop_agent.py --real       # 5. same guard, a real model (recorded qwen2.5:3b by default)
python check.py                   # kill-switch + estimate within 25% + tests
```

`--real --no-guard` is refused on purpose.

## Files

`starter/guard.py` (yours) · `solution/guard.py` (reference; CI runs it) · `loop_agent.py` ·
`mock_provider.py` (OpenAI-style, returns `429 project_spend_limit_exceeded` after the limit) ·
`estimate.py` · `fixtures/` (real loop on qwen2.5:3b) · `check.py`
