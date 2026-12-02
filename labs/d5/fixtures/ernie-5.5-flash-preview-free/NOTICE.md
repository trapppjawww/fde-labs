# Hosted `:free` reference recordings

These fixtures are a hosted `:free` reference, not the official gold.

- Recorded 2026-12-01 on OpenRouter `baidu/ernie-5.5-flash-preview:free` (usage 0, $0).
- Official gold is the deterministic pack builder in `solution/` ($0, no model). There is no qwen write-up recording.
- Write-up score: **2/2**.
- Hosted runs used a higher output cap: in `LAB_REFERENCE=1`, labkit floors `max_tokens` to 512 for this model (`labkit/reasoning.json`, `reference_max_tokens`). These answers were recorded at that floor.
- No API keys are stored in these files.
