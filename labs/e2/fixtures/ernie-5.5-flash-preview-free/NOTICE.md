# Hosted `:free` reference recordings

These fixtures are a hosted `:free` reference, not the official gold.

- Recorded 2026-12-01 on OpenRouter `baidu/ernie-5.5-flash-preview:free` (usage 0, $0).
- Official graded and CI recordings stay in `../qwen2.5-3b/` (local Ollama, unchanged).
- Write-up score: **2/2**, same as the qwen gold 2/2.
- Hosted runs used a higher output cap: in `LAB_REFERENCE=1`, labkit floors `max_tokens` to 512 for this model (`labkit/reasoning.json`, `reference_max_tokens`). The empty `holds` answer was re-recorded at that floor; `violations` already succeeded at the lab cap of 80 and was kept. Local qwen gold still uses the lab's original `max_tokens`.
- No API keys are stored in these files.
