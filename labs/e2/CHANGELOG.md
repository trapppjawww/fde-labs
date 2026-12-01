# e2 changelog

## v1 — 2026-12-01

- First version: ingest a fictional Inkwell Office data dump (CRM CSV, warehouse spreadsheet, invoice PDFs, mailbox), discover the real schema, clean it to a customer data contract, and write a data-quality report.
- Every person, company, email, phone, order and message was invented for the lab. Emails use reserved `.example` domains; phones use the 555-0100–555-0199 range. No real personal data.
- Sealed 10-order holdout dump graded by `check.py`. Optional report-reading agent recorded on Ollama `qwen2.5:3b` (local, $0).
