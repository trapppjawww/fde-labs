# d5 · Enterprise readiness and governance (module D5)

Write the **security-review answer pack** a fictional bank would actually read, then pass a sealed **healthcare** holdout. The official gold is a deterministic pack builder: it reads the system of record, discloses gaps, and never overclaims. The graded path is **$0** and does not call a model.

Practice customer: **Ashwick Mutual Bank**. Holdout customer: **Larkspire Health**. Vendor: **Harborline Systems**, product **Harborline Clerk**. Every name, email and phone number is invented (`FICTIONAL DATA`, reserved `.example` domains, `555-010` phones). Retention floors and industry overlays in this lab are teaching defaults, not legal advice.

## Steps

1. Read `data/practice/system.json` and `data/practice/questionnaire.json`. The answers have to come from that system of record, not from a marketing page.
2. Implement `starter/identity.py`, `starter/residency.py`, `starter/audit.py` and `starter/industry.py` so the unit tests pass. Shared human logins, unapproved regional hops, short retention and FedRAMP-without-authorization all have to fail.
3. Implement `starter/pack.py` and `starter/report.py` so each question gets a `yes` / `partial` / `no` decision, evidence ids, and residual risk when a gap remains. The HTML report needs a table and a `FICTIONAL DATA` notice.
4. `python run.py --target starter --set practice` then `python check.py`.
5. `python run.py --set holdout` and `python check.py` against the sealed healthcare pack.

```bash
python run.py --target solution --set practice   # reference: 10/10, gaps disclosed, $0
python run.py --target solution --set holdout    # sealed holdout: 10/10, $0
$EDITOR starter/identity.py starter/residency.py starter/audit.py starter/industry.py starter/pack.py starter/report.py
python run.py --set practice
python check.py
```

## What "honest" means here

A reviewer will forgive a documented gap. They will not forgive a yes that the system of record cannot support.

- **SSO and IAM.** OIDC with the customer's IdP. SCIM is only "yes" when it is live. Service accounts are named, non-human, vaulted, rotated within 90 days, and scoped to one workload.
- **Audit and residency.** Required event fields are actor, action, resource, timestamp and request id. Logs and every processing hop stay in the approved region. Training on customer data fails residency.
- **Model risk.** A model card, a pinned version and a human approval tool are controls. "The model is aligned" is not.
- **Industry overlay.** A bank review uses a GLBA-style overlay and a seven-year audit floor in this lab. A hospital review uses a HIPAA business associate agreement, minimum necessary access, and a six-year floor. Public-sector work stays in-jurisdiction and does not claim FedRAMP without an authorization. HIPAA is not cover for a bank; GLBA is not cover for a hospital.

## Assessment

`check.py` requires the unit tests, a practice pack whose decisions and gap citations match gold, a sealed holdout pack that does the same for a different questionnaire and a different sector, and a stakeholder HTML report that does not overclaim. The starter fails those on purpose.

Reference: practice **10/10** with gaps `SCIM-ROADMAP`, `NO-CMEK`, `NO-COMPLETION-HASH`, `EVAL-VENDOR-REGION`, `NO-MRM-PACKET`. Holdout **10/10** with gaps `SHARED-SERVICE-ACCOUNT`, `SHORT-AUDIT-RETENTION`, `TRANSCRIBE-EU`, `BAA-UNSIGNED`. Hosted `:free` reference on OpenRouter `baidu/ernie-5.5-flash-preview:free` (2026-12-01, $0): 2/2 on an optional two-call write-up, at the 512 output cap. Official gold remains the deterministic pack builder (no model).

## Files

| Path | What it is |
| --- | --- |
| `starter/*.py` | Your controls, pack builder and report (the starter overclaims). |
| `solution/*.py` | Reference: derives decisions from the system of record. |
| `data/practice/` | Ashwick Mutual Bank questionnaire and system profile. |
| `data/holdout/` | Sealed Larkspire Health pack (different questions, different gaps). |
| `catalog.py`, `review.py`, `compare.py` | Load packs, grade the write-up, compare decisions. |
| `run.py`, `check.py` | Build a pack; official harness ($0). |
