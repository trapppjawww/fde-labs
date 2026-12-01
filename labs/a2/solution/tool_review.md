# Tool review: what happened to each of the 15 bad tools

Fate is `merged into <tool>`, `renamed to <tool>` or `dropped`. Why: at least 8 words.

| Bad tool | Fate | Why |
|---|---|---|
| get | merged into crm_get_account | A generic get-by-internal-id needs ids the model never sees; the overview tool takes the company name people actually say. |
| search | merged into crm_find_contacts | Case-sensitive search returning bare ids forced a second call per hit; one fuzzy search returns the useful fields at once. |
| contact_lookup_v2 | merged into crm_find_contacts | An exact-email-only lookup with a version suffix confused the model; email is just another field the people search matches. |
| list_all_contacts | dropped | Dumping every contact costs thousands of tokens per call; filtered search with a limit returns only what the task needs. |
| getCompany | merged into crm_get_account | Needed an internal company id and returned a bare record; the overview resolves names and adds owner, deals and notes. |
| company_details_full | merged into crm_get_account | Cryptic include flags and full dumps; the overview always returns a short, fixed summary that answers most account questions. |
| list_deals | merged into crm_find_deals | Fixed pages of four with no total or next signal made pipeline questions impossible; filters, sort and totals replace paging. |
| deal_info | merged into crm_find_deals | A separate by-id read duplicated the search; deal lines from the search and the overview already carry every field needed. |
| upd_deal_stage | renamed to crm_update_deal_stage | Free-text stages let 'won' be saved as garbage; the stage is now an enum and the deal can be named instead of numbered. |
| update | dropped | A generic field updater lets the model change anything, including fields it should never touch; each allowed change gets its own tool. |
| add_note_to_thing | renamed to crm_add_note | The numeric type code 1/2/3 was undocumented; an enum of contact, company or deal plus a name lookup removes the guessing. |
| create_task | renamed to crm_create_task | Due dates were stored as typed text like 'next friday'; the new tool resolves relative dates, rejects bad ones and echoes the weekday. |
| find_tasks | dropped | No task in this workload reads tasks back, and every extra tool costs definition tokens on every single call. |
| query | dropped | A fake SQL endpoint invites the model to write queries it cannot get right; purpose-built filters cover the real questions. |
| user_info | merged into crm_find_deals | Reps are referenced by name or 'me' inside the deal and task tools, so a separate user lookup by id is unnecessary. |
