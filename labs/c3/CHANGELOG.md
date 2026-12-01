# c3 changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## 1 (2026-12-01)

- First version: five code-based binary evaluators, one binary LLM judge (faithfulness
  to tool results), a 200-case labeled golden set with a dev/test split, and a harness
  that reports a confusion matrix, precision, fail-class recall and Cohen's kappa on
  held-out test. Reference judge recorded on Ollama qwen2.5:3b (local, $0).
