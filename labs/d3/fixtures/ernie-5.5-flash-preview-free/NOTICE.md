# Hosted `:free` reference recordings

These fixtures are a hosted `:free` reference, not the official gold.

- Recorded 2026-12-01 on OpenRouter `baidu/ernie-5.5-flash-preview:free` (usage 0, $0).
- Official graded and CI recordings stay in `../qwen2.5-3b/` (local Ollama, unchanged).
- Write-up score: **2/2**, same as the qwen gold 2/2.
- Hosted runs used a higher output cap in `LAB_REFERENCE=1` (a 512 `max_tokens` floor in `labkit/reasoning.json`). These two answers already succeeded at the lab's original cap (120) and were kept. Local qwen gold is unchanged.
- No API keys are stored in these files.
