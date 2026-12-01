# d4 changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): write-up agent **2/2**, same as the local qwen2.5-3b gold. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1) so a reasoning model can emit a visible label; official gold is unchanged.

## v1 — 2026-12-01

- First version: cut the billed cost of a 24-case support eval by 50% with no score drop.
- Costs are computed from this lab's `pricing.json` (Research, USD per 1M tokens, standard on-demand, checked 2026-12-01) via `labkit.pricing.estimate_cost`. The cheap path is billed as `gpt-6-luna` ($0.10 / $0.50), the expensive path as `gpt-6.1-terra` ($1.00 / $5.00). A cache hit is $0 because the model is not called; this file does not invent a cached-input rate.
- Wall times are measured on this box. Tool lookups sleep 80 ms to stand in for I/O. Those numbers are not a hosted-API latency.
- Sealed 12-case holdout graded by `check.py`. Optional report-reading agent recorded on Ollama `qwen2.5:3b` (local, $0).
