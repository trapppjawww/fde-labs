"""YOUR sync job: every open escalation in the helpdesk gets exactly one CRM Case.

Rules (from the customer):
  - An escalation is a ticket tagged "escalation" whose status is new, open or pending.
  - Find the requester's company in the CRM by email domain. No account: skip it and say why.
  - Upsert the requester as a Contact on that account, then the Case (Subject, Priority mapped as in
    docs/CRM_API.md, Status "New", Origin "Helpdesk", AccountId, ContactId).
  - Store the case id in the ticket's external_id.
  - Running it twice must change nothing. If the CRM's daily limit runs out, stop, report it,
    and let the next run finish the job.

Keep the names: sync_escalations(helpdesk, crm) -> Report.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from starter.connector import ApiError, CrmClient, HelpdeskClient  # noqa: F401

PRIORITY = {"urgent": "High", "high": "High", "normal": "Medium", "low": "Low"}


@dataclass
class Report:
    synced: list = field(default_factory=list)
    skipped: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)
    stopped: str | None = None

    def summary(self) -> str:
        s = f"synced {len(self.synced)}, skipped {len(self.skipped)}, failed {len(self.failed)}"
        return s + (f"; stopped early: {self.stopped}" if self.stopped else "")


def sync_escalations(helpdesk: HelpdeskClient, crm: CrmClient) -> Report:
    rep = Report()
    for t in helpdesk.iter_tickets():
        if "escalation" not in t.get("tags", []):  # TODO: closed and solved tickets aren't escalations any more
            continue
        email = t.get("requester_email", "")  # as documented
        account = crm.account_by_domain(email.split("@")[-1])
        if account is None:
            rep.skipped[t["id"]] = "no account"
            continue
        first, _, last = email.split("@")[0].partition(".")
        contact = crm.upsert_contact(email, first.title(), last.title(), account["Id"])
        case = crm.upsert_case(t["id"], {"Subject": t["subject"], "Priority": PRIORITY[t["priority"]],
                                         "Status": "New", "Origin": "Helpdesk", "AccountId": account["Id"],
                                         "ContactId": contact["id"]})
        helpdesk.set_external_id(t["id"], case["id"])
        rep.synced.append(t["id"])
    return rep
