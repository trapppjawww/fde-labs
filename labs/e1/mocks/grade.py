"""Build clients for a target (starter|solution) against a MockWorld, and grade the final state."""

from __future__ import annotations

from mocks import data


def clients(world, mod, *, sleeps=None, log=None, timeout=0.3, **http):
    """mod: the target's connector module. Returns (helpdesk, crm) wired to the mock world."""
    kw = dict(timeout=timeout, sleep=(sleeps.append if sleeps is not None else (lambda s: None)), **http)
    if log is not None:
        kw["log"] = log.append
    e = world.env()
    hd = mod.HelpdeskClient(e["E1_HELPDESK_URL"], e["E1_HELPDESK_TOKEN"], **kw)
    crm = mod.CrmClient(e["E1_CRM_URL"], e["E1_CRM_CLIENT_ID"], e["E1_CRM_CLIENT_SECRET"], **kw)
    return hd, crm


def eligible() -> list[int]:
    return [t["id"] for t in data.TICKETS if "escalation" in t["tags"] and t["status"] in ("new", "open", "pending")]


def no_account() -> set[int]:
    domains = {a["Email_Domain__c"] for a in data.ACCOUNTS}
    users = {u["id"]: u for u in data.USERS}
    return {t for t in eligible()
            if users[next(x for x in data.TICKETS if x["id"] == t)["requester_id"]]["email"].split("@")[1] not in domains}


def problems(state: dict, *, complete: bool = True) -> list[str]:
    """Invariants after a sync. complete=False: a run that stopped early (no missing-case check)."""
    out = []
    cases = state["crm"]["Case"]
    tickets = {t["id"]: t for t in state["helpdesk"]["tickets"]}
    users = {u["id"]: u for u in data.USERS}
    accounts = {a["Email_Domain__c"]: a for a in data.ACCOUNTS}
    by_ticket: dict[str, list] = {}
    for c in cases:
        by_ticket.setdefault(str(c.get("Helpdesk_Ticket_Id__c")), []).append(c)
    for tid, cs in by_ticket.items():
        if len(cs) > 1:
            out.append(f"ticket {tid} has {len(cs)} cases (duplicates)")
    want = [t for t in eligible() if t not in no_account()]
    for tid in want:
        cs = by_ticket.get(str(tid), [])
        if not cs:
            if complete:
                out.append(f"ticket {tid} has no case")
            continue
        c, t = cs[0], next(x for x in data.TICKETS if x["id"] == tid)
        email = users[t["requester_id"]]["email"]
        acc = accounts[email.split("@")[1]]
        exp = {"Subject": t["subject"], "Priority": data.PRIORITY_MAP[t["priority"]], "AccountId": acc["Id"],
               "Origin": "Helpdesk"}
        for k, v in exp.items():
            if c.get(k) != v:
                out.append(f"case for ticket {tid}: {k}={c.get(k)!r}, want {v!r}")
        contact = next((x for x in state["crm"]["Contact"] if x["Id"] == c.get("ContactId")), None)
        if contact is None or str(contact.get("Email__c", "")).lower() != email:
            out.append(f"case for ticket {tid}: ContactId should point at the contact {email}")
        if complete and tickets[tid].get("external_id") != c["Id"]:
            out.append(f"ticket {tid}: external_id={tickets[tid].get('external_id')!r}, want the case id {c['Id']}")
    for tid in set(by_ticket) - {str(t) for t in want}:
        out.append(f"ticket {tid} should not have a case (not an open escalation, or no CRM account)")
    emails = [str(c.get("Email__c", "")).lower() for c in state["crm"]["Contact"]]
    dup = {e for e in emails if emails.count(e) > 1}
    if dup:
        out.append(f"duplicate contacts: {sorted(dup)}")
    if state["foreign_hits"]:
        out.append("a request went to a foreign host (links.next pointed elsewhere)")
    return out


def run_plan(plan: dict, conn, syn) -> list[str]:
    """Run one fault plan end to end with a target's connector and sync. Returns problems (empty = pass)."""
    from mocks.server import MockWorld

    out: list[str] = []
    with MockWorld(plan["rules"]) as w:
        log: list = []
        hd, crm = clients(w, conn, log=log)
        rep, crashed = None, None
        try:
            rep = syn.sync_escalations(hd, crm)
        except conn.ApiError as e:
            crashed = e
        except Exception as e:  # noqa: BLE001
            return [f"sync crashed: {type(e).__name__}: {e}"[:300]]
        st = w.state()
        if plan.get("foreign"):
            if st["foreign_hits"]:
                out.append("followed a links.next to a foreign host")
            return out
        if crashed is not None:
            return [f"sync raised instead of finishing: {crashed}"[:300]]
        if plan.get("limit"):
            n403 = sum(1 for r in st["requests"] if r["status"] == 403)
            if n403 != 1:
                out.append(f"{n403} requests after the CRM's REQUEST_LIMIT_EXCEEDED (want exactly 1: stop there)")
            if not getattr(rep, "stopped", None):
                out.append("report.stopped is empty after the daily limit was hit")
            out += problems(st, complete=False)
            w.reset_limit()
            hd, crm = clients(w, conn, log=log)
            syn.sync_escalations(hd, crm)
            st = w.state()
        out += problems(st)
        blob = " ".join(map(str, log))
        for name, secret in w.creds.items():
            if name != "crm_client_id" and secret[3:] in blob:
                out.append(f"{name} appears in the request log")
    return out
