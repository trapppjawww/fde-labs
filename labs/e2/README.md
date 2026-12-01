# e2 · Dirty data (module E2)

A customer sent "the export you asked for": a CRM CSV, a warehouse spreadsheet, a
folder of invoice PDFs, and a mailbox. Their cover note is incomplete, the headers
are typo'd, dates and money use more than one format, some rows are duplicates, a
totals footer is not an order, one amount has an extra zero, a cancellation lives
only in email, and one order never made it into the spreadsheet. You **discover
the real schema**, **clean the dump to a data contract**, and **prove it** with a
data-quality report and pipeline tests.

**Every record is fictional.** There is no real personal data and no real customer
export. Emails use reserved `.example` domains (RFC 2606). Phones use the
555-0100–555-0199 range reserved for fiction. Company names such as Contoso and
Fabrikam are well-known sample firms. See [NOTICE.md](NOTICE.md).

The graded path is local and **$0**. Spreadsheets, PDFs and the mailbox are read
with the standard library (`formats/`). No hosted API is called.

| | |
|---|---|
| Version | `e2-v1` |
| Last verified | 2026-12-01, GitHub Actions (recorded, Python 3.10 and 3.12) ([CHANGELOG](CHANGELOG.md)) |
| Time | ~3 h |
| Cost | $0. The pipeline never calls a model. The optional agent replays recordings, or runs on Ollama ($0) or a live key (two short calls, well under $0.01). |

## Steps

```bash
cp .env.example .env
python run.py --target solution     # 1. the reference: cleaned tables + runs/report.html ($0)
python run.py                       # 2. YOUR starter: it only glances at the CRM CSV
$EDITOR starter/extract.py starter/clean.py starter/validate.py starter/discover.py starter/pipeline.py starter/report.py
python run.py                       # 3. your path, including the Notes sheet, invoices and mailbox
python check.py                     # practice + sealed holdout + report review
```

`python check.py --ci` is what CI runs against the reference (`solution/`), still $0.

## What you are building

1. **Schema discovery.** The customer's README guesses the spreadsheet columns are
   `OrderID, Amount, State` and the CRM has `Name, Email, Phone`. Look at the files.
   The CRM header is `emial`. Dates arrive as ISO, `11/18/2026`, `11/22/26`,
   `10 Nov 2026`, `2026.11.16`, and an Excel serial. Money arrives as `$42.00`,
   `USD 27.00`, `9,50` (a European decimal comma — not 950), and a typo'd `420.00`.
2. **PDFs, spreadsheets and email.** The lab's `.xlsx`, invoices and `inbox.mbox`
   are synthetic and simple on purpose (stdlib readers in `formats/`). A Notes
   sheet corrects two amounts. A cover PDF is not an invoice. Mail both cancels an
   order and carries an order the spreadsheet never saw, plus a missing phone.
3. **ETL.** Normalize dates to ISO, money to a number of USD, statuses to a small
   enum, phones to `+1-555-010-xxxx`. Dedupe customers by email. Drop the TOTAL
   footer and the leftover `N/A` test row. Prefer a Notes-sheet or invoice amount
   when the spreadsheet is wrong. An email cancellation overrides the sheet.
4. **A data contract.** `data/contract.json` is the agreement for the *cleaned*
   tables: required fields, unique keys, ISO dates, a status enum, reserved-domain
   emails, fictional 555 phones, and foreign keys. A row that fails it does not
   ship. Your `validate.py` has to actually reject a bad row.

The starter trusts the README, reads only the CSV (and misses the `emial` header),
and dumps JSON as a report. That is the failure the harness is there to catch.

## Assessment

`check.py` (and `check.py --ci` against the reference) requires:

- the unit tests (xlsx/pdf/mbox, fictional-data guards, normalize helpers, contract, pipeline)
- **practice:** cleaned tables match `data/practice/expected.json` (6 customers, 15 orders, 7 invoices) and the contract holds
- **sealed holdout:** the same bar on `data/holdout/` (6 customers, 10 orders, 5 invoices). Do not tune the write-up to this folder.
- a stakeholder HTML report that states **FICTIONAL DATA**, the discovered schema (including `emial`), the typo/correction, the email cancellation, and that the contract holds
- both dumps stay synthetic (`.example` emails, 555 phones, a FICTIONAL DATA notice)

## Reference results

Local run, 2026-12-01, $0:

- Practice: 6 customers, 15 orders, 7 invoices, contract holds. ORD-107 typo 420.00 → 42.00; ORD-108 cancelled by email; ORD-112 added from mail; Litware phone filled from a signature.
- Sealed holdout: 6 customers, 10 orders, 5 invoices, contract holds.
- Starter: 0 orders, 0 invoices, contract not actually checked, report is raw JSON.
- Optional recorded agent on Ollama `qwen2.5:3b`: 2/2 (CONTRACT HOLDS / CONTRACT VIOLATIONS).

## Files

| Path | What |
|---|---|
| `NOTICE.md` | Fictional-data policy. |
| `data/contract.json` | The cleaned-data agreement. |
| `data/practice/dump/` | The messy practice export. |
| `data/practice/expected.json` | Gold cleaned tables for practice. |
| `data/holdout/` | Sealed dump + gold, graded by `check.py`. |
| `formats/` | Stdlib xlsx, PDF and mbox readers/writers. |
| `scripts/build_dump.py` | Regenerates the dumps from the gold tables in that file. |
| `starter/` | Your extract, clean, validate, discover, pipeline, report. |
| `solution/` | Reference. CI runs this. |
| `run.py` | Writes `runs/clean.json` and `runs/report.html`. |
| `agent.py` | Optional: read a report, say CONTRACT HOLDS or CONTRACT VIOLATIONS. |
| `check.py` | The harness. |

## Optional agent

```bash
python agent.py --target solution          # recorded fixtures, $0
# LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b LAB_RECORD=1 LAB_FIXTURE_SET=qwen2.5-3b \
#     python agent.py --target solution
```
