# c5 changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): write-up agent **2/2**, same as the local qwen2.5-3b gold. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1) so a reasoning model can emit a visible label; official gold is unchanged.

## 1.0.0 — 2026-12-01

- First version: eval-driven CI for a 40-case returns set, with Wilson intervals, a regression gate, and a one-page stakeholder dashboard.
- L.11: the GitHub Actions workflow lives in `templates/eval-gate.yml` and is copied into *your* repo with `scripts/install_workflow.py`. It is not under `.github/workflows` of the course repositories and will not run there. The installer refuses `trapppjawww/fde-labs` and `trapppjawww/fde-learn`.
- The graded path is local and $0: `python run_ci.py` runs the same command the template would run. `act` is documented as optional and is not required (this lab does not use Docker).
- Sealed exams: a regressing PR (16/40) and a holdout regression (14/40) are blocked; an improved PR (38/40) is allowed; n=8 is blocked as too small. Recorded agent 2/2 on Ollama qwen2.5:3b.
