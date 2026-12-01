# e2 changelog

Last verified: 2026-12-01, on GitHub Actions in recorded mode (Python 3.10 and 3.12): https://github.com/trapppjawww/fde-labs/actions/runs/46768712961.

## Unreleased
- Hosted `:free` reference fixture set `ernie-5.5-flash-preview-free` on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): write-up agent **2/2**, same as the local qwen2.5-3b gold. Hosted runs use a higher output cap (`reference_max_tokens` 512 in labkit 1.3.1) so a reasoning model can emit a visible label; official gold is unchanged.

## v1 — 2026-12-01

- First version: ingest a fictional Inkwell Office data dump (CRM CSV, warehouse spreadsheet, invoice PDFs, mailbox), discover the real schema, clean it to a customer data contract, and write a data-quality report.
- Every person, company, email, phone, order and message was invented for the lab. Emails use reserved `.example` domains; phones use the 555-0100–555-0199 range. No real personal data.
- Sealed 10-order holdout dump graded by `check.py`. Optional report-reading agent recorded on Ollama `qwen2.5:3b` (local, $0).
