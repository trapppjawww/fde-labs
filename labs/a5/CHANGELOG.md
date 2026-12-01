# a5 changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## 1 (2026-12-01)

- First version: an 18-document Initech knowledge dump (markdown, HTML, OCR, a
  simple text PDF, stale duplicates, ACL metadata), a stdlib hybrid retriever
  (BM25 + hashed n-gram vectors + RRF), and a citation-grounded agent. Assessment
  is recall@5, a faithfulness check, and zero ACL leaks. Reference agent recorded
  on Ollama qwen2.5:3b (local, $0).
