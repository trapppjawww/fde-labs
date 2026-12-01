"""Reference sync job: every open escalation in the helpdesk gets exactly one CRM Case.

Safe to run again and again: contacts and cases are upserted by external ID, and the helpdesk
write is a PUT. If the CRM's daily limit runs out, stop, report what's done, and let the next
run pick up the rest.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from solution.connector import ApiError, CrmClient, HelpdeskClient

PRIORITY = {"urgent": "High", "high": "High", "normal": "Medium", "low": "Low"}
OPEN = {"new", "open", "pending"}


@dataclass
class Report:
    synced: list = field(default_factory=list)      # ticket ids with a case now
    skipped: dict = field(default_factory=dict)     # ticket id -> reason
    failed: dict = field(default_factory=dict)      # ticket id -> error message
    stopped: str | None = None                      # why the run ended early, if it did

    def summary(self) -> str:
        s = f"synced {len(self.synced)}, skipped {len(self.skipped)}, failed {len(self.failed)}"
        return s + (f"; stopped early: {self.stopped}" if self.stopped else "")


def sync_escalations(helpdesk: HelpdeskClient, crm: CrmClient) -> Report:
    rep = Report()
    for t in helpdesk.iter_tickets(page_size=10):
        if "escalation" not in t.get("tags", []) or t.get("status") not in OPEN:
            continue
        try:
            user = helpdesk.get_user(t["requester_id"])
            email = user["email"].strip().lower()
            account = crm.account_by_domain(email.rsplit("@", 1)[1])
            if account is None:
                rep.skipped[t["id"]] = f"no CRM account for {email.rsplit('@', 1)[1]}"
                continue
            first, _, last = user["name"].partition(" ")
            contact = crm.upsert_contact(email, first, last or first, account["Id"])
            case = crm.upsert_case(t["id"], {
                "Subject": t["subject"], "Priority": PRIORITY.get(t.get("priority"), "Medium"),
                "Status": "New", "Origin": "Helpdesk", "AccountId": account["Id"], "ContactId": contact["id"]})
            if t.get("external_id") != case["id"]:
                helpdesk.set_external_id(t["id"], case["id"])
            rep.synced.append(t["id"])
        except ApiError as e:
            if e.code == "REQUEST_LIMIT_EXCEEDED":
                rep.stopped = "CRM daily API limit reached; rerun after it resets (the sync is safe to repeat)"
                rep.failed[t["id"]] = str(e)
                return rep
            if e.code == "FOREIGN_URL":
                raise
            rep.failed[t["id"]] = str(e)
    return rep
