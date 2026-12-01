"""Two read-only tools that put YOUR connector in front of a model (A2's rules, E1's plumbing).

A connector failure becomes an actionable tool result, not a crash: the model is told what failed,
whether retrying could help, and what to tell the user.
"""

from __future__ import annotations

TOOLS = [
    {"name": "helpdesk_find_escalations",
     "description": ("List open escalated helpdesk tickets, optionally for one company. One line per ticket: "
                     "ticket id | subject | helpdesk priority | requester | company domain | linked CRM case number and its "
                     "priority (or 'no CRM case')."),
     "parameters": {"type": "object", "properties": {
         "company": {"type": "string", "description": "Company name or email domain, e.g. 'Globex' or 'globex.example'. Empty for all."}}}},
    {"name": "crm_account_cases",
     "description": ("Show one CRM account and all its cases: case number, case id, subject, priority, status and "
                     "the helpdesk ticket id each case came from."),
     "parameters": {"type": "object", "properties": {
         "company": {"type": "string", "description": "Company email domain, e.g. 'initech.example', or the first word of its name, e.g. 'Initech'."}},
         "required": ["company"]}},
]

OPEN = {"new", "open", "pending"}


def _domains(company: str) -> list[str]:
    """'Globex' -> globex.example; 'Pied Piper' -> piedpiper.example, pied.example; a domain stays as is."""
    c = company.strip().lower()
    if not c:
        return []
    if "." in c:
        return [c]
    words = [w for w in c.replace(",", " ").split() if w not in ("inc", "corp", "corporation", "ltd", "llc")]
    return list(dict.fromkeys(["".join(words) + ".example", words[0] + ".example"])) if words else []


def call(helpdesk, crm, ApiError, name: str, args: dict) -> str:
    try:
        if name == "helpdesk_find_escalations":
            wants = _domains(str(args.get("company") or ""))
            lines = []
            for t in helpdesk.iter_tickets(page_size=10):
                if "escalation" not in t.get("tags", []) or t.get("status") not in OPEN:
                    continue
                u = helpdesk.get_user(t["requester_id"])
                dom = u["email"].split("@")[1]
                if wants and dom not in wants:
                    continue
                case = "no CRM case"
                if t.get("external_id"):
                    c = crm.call("GET", f"/sobjects/Case/{t['external_id']}").data
                    case = f"CRM case {c['CaseNumber']} ({c['Priority']} priority)"
                lines.append(f"ticket {t['id']} | {t['subject']} | helpdesk priority {t['priority']} | {u['name']} | {dom} | {case}")
            return "\n".join(lines) or f"No open escalations{' for ' + wants[0] if wants else ''}."
        if name == "crm_account_cases":
            doms = _domains(str(args.get("company") or ""))
            if not doms:
                return "Error: pass company, e.g. company='Initech'."
            acc, dom = None, doms[0]
            for dom in doms:
                acc = crm.account_by_domain(dom)
                if acc:
                    break
            if acc is None:
                return f"No CRM account has the email domain {' or '.join(doms)}. Check the spelling, or the company isn't in the CRM."
            cases = crm.call("GET", f"/sobjects/Account/{acc['Id']}/Cases").data["records"]
            head = f"Account {acc['Name']} ({acc['Id']}, {dom}): {len(cases)} case(s)"
            return "\n".join([head] + [f"case {c['CaseNumber']} | {c['Id']} | {c['Subject']} | {c['Priority']} | "
                                       f"{c['Status']} | ticket {c.get('Helpdesk_Ticket_Id__c')}" for c in cases])
        return f"Error: unknown tool {name}. Use helpdesk_find_escalations or crm_account_cases."
    except ApiError as e:
        if getattr(e, "code", "") == "REQUEST_LIMIT_EXCEEDED":
            return ("Error: the CRM's daily API limit is used up, so CRM data is unavailable until it resets. "
                    "Retrying now won't help. Tell the user that, and share only what you already know.")
        return (f"Error: the {name.split('_')[0]} API failed after retries ({getattr(e, 'status', None)} "
                f"{getattr(e, 'code', '')}). Tell the user the data is unavailable right now; don't guess.")
