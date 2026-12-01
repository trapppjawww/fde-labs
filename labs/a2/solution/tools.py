"""Reference tool set: 6 workflow-shaped tools instead of 15 endpoint wrappers.

Design choices (see README "What changed and why"):
- One tool per job the agent does (find people, see an account, find deals, change a stage,
  write a note, create a task), namespaced crm_*.
- Callers use the names people say ("Globex", "Dana Lee", "me"); IDs are optional.
- Enums for stages and note targets; dates as YYYY-MM-DD or a few relative phrases resolved in code.
- Short, line-per-record results with totals, a limit, and a "how to narrow" hint.
- Every error says what was wrong and what to call next.
"""

from __future__ import annotations

import datetime as dt
import re

from crm import CRM, OPEN_STAGES, STAGES, ToolError, fuzzy, money, parse_date

STAGE_HELP = "prospecting, qualified, proposal, negotiation, closed_won (won) or closed_lost (lost)"

TOOLS = [
    {
        "name": "crm_find_contacts",
        "description": (
            "Find people in the CRM by name, company and/or job title. Spelling can be approximate. "
            "Returns one line per person: id | name | title | company | email | phone. "
            "Use it for any question about a person's email, phone or title."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Full or partial person name, e.g. 'Dana Lee' or 'Smith'."},
                "company": {"type": "string", "description": "Company name or domain, e.g. 'Globex'."},
                "title": {"type": "string", "description": "Words from the job title, e.g. 'CTO' or 'security'."},
                "limit": {"type": "integer", "description": "Max people to return (default 5, max 20)."},
            },
        },
    },
    {
        "name": "crm_get_account",
        "description": (
            "One-call overview of a company: owner, contacts, open deals with stage, amount and close date, "
            "the total open pipeline, and the latest notes. Use it before acting on anything at a company."
        ),
        "parameters": {
            "type": "object",
            "properties": {"company": {"type": "string", "description": "Company name or domain, e.g. 'Initech'."}},
            "required": ["company"],
        },
    },
    {
        "name": "crm_find_deals",
        "description": (
            "Search deals across the pipeline with filters, sorted and totalled. Returns one line per deal "
            "(id | name | company | stage | amount | close date | owner) plus the count and sum of all matches. "
            "Use it for pipeline questions (largest, closing soon, owned by someone, value per company)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "company": {"type": "string", "description": "Company name or domain."},
                "owner": {"type": "string", "description": "Sales rep name or email, or 'me' for the current user."},
                "stage": {"type": "string", "enum": ["open"] + STAGES,
                          "description": "'open' = not closed (default). Or one exact stage."},
                "closing_from": {"type": "string", "description": "Earliest close date, YYYY-MM-DD (inclusive)."},
                "closing_to": {"type": "string", "description": "Latest close date, YYYY-MM-DD (inclusive)."},
                "sort": {"type": "string", "enum": ["amount_desc", "close_date"], "description": "Default amount_desc."},
                "limit": {"type": "integer", "description": "Max deals to list (default 10). Totals always cover all matches."},
            },
        },
    },
    {
        "name": "crm_update_deal_stage",
        "description": (
            "Move one deal to a new pipeline stage. Identify the deal by its id (dl_...) or its name. "
            "Use closed_won when a deal is won and closed_lost when it is lost."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "deal": {"type": "string", "description": "The deal's name as the user said it, e.g. 'Initech renewal', or an id (dl_...) you got from another tool."},
                "stage": {"type": "string", "enum": STAGES, "description": "The new stage."},
            },
            "required": ["deal", "stage"],
        },
    },
    {
        "name": "crm_add_note",
        "description": "Attach a short note to a contact, company or deal, found by name or id.",
        "parameters": {
            "type": "object",
            "properties": {
                "about": {"type": "string", "enum": ["contact", "company", "deal"], "description": "What the note is about."},
                "name": {"type": "string", "description": "Name or id of that contact, company or deal."},
                "text": {"type": "string", "description": "The note, one or two sentences."},
            },
            "required": ["about", "name", "text"],
        },
    },
    {
        "name": "crm_create_task",
        "description": (
            "Create a to-do for a sales rep, optionally linked to a contact, company or deal. "
            "Pass relative due dates the way the user said them; the tool resolves them and echoes the weekday."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "What to do, e.g. 'Call Dana Lee about pricing'."},
                "due_date": {"type": "string", "description": "YYYY-MM-DD, or one of: 'today', 'tomorrow', "
                             "'in 3 days', 'in 2 weeks', 'this friday'. The tool works out the date."},
                "assignee": {"type": "string", "description": "Rep name or email, or 'me' (default)."},
                "related_to": {"type": "string", "description": "Optional contact, company or deal name or id."},
            },
            "required": ["title", "due_date"],
        },
    },
]


# ---------------------------------------------------------------- resolution helpers

def _company(crm: CRM, q: str) -> dict:
    hits = fuzzy(crm.table("companies"), q, keys=("name", "domain", "id"))
    if not hits:
        names = ", ".join(c["name"] for c in crm.table("companies"))
        raise ToolError(f"No company matches '{q}'. Companies in this CRM: {names}.")
    return hits[0][1]


def _rep(crm: CRM, q: str | None) -> dict:
    if not q or str(q).strip().lower() in ("me", "myself", "i"):
        return crm.rep(crm.data["me"])
    hits = fuzzy(crm.table("reps"), q, keys=("name", "email", "id"))
    if not hits:
        names = ", ".join(r["name"] for r in crm.table("reps"))
        raise ToolError(f"No sales rep matches '{q}'. Reps: {names}, or use 'me'.")
    return hits[0][1]


def _deal(crm: CRM, q: str) -> dict:
    rec = crm.by_id(str(q).strip())
    if rec and rec["id"].startswith("dl_"):
        return rec
    if str(q).strip().lower().startswith("dl_"):
        raise ToolError(f"There is no deal with id {q}. Pass the deal's name as the user said it "
                        "(e.g. 'Initech renewal'), or look up the id with crm_find_deals(company=...).")
    hits = fuzzy(crm.table("deals"), q, keys=("name",))
    if not hits:
        raise ToolError(f"No deal matches '{q}'. Find it with crm_find_deals(company=...) and pass its id (dl_...).")
    if len(hits) > 1 and hits[0][0] == hits[1][0] and hits[0][0] < 1.0:
        opts = "; ".join(f"{d['id']} {d['name']}" for _, d in hits[:4])
        raise ToolError(f"'{q}' matches several deals: {opts}. Call again with the id.")
    return hits[0][1]


def _target(crm: CRM, about: str, q: str) -> dict:
    table = {"contact": "contacts", "company": "companies", "deal": "deals"}.get(about)
    if table is None:
        raise ToolError("about must be one of: contact, company, deal.")
    rec = crm.by_id(str(q).strip())
    if rec and rec in crm.table(table):
        return rec
    if about == "company":
        return _company(crm, q)
    if about == "deal":
        return _deal(crm, q)
    hits = fuzzy(crm.table("contacts"), q, keys=("name", "email"))
    if not hits:
        raise ToolError(f"No contact matches '{q}'. Look them up with crm_find_contacts(name=...) first.")
    return hits[0][1]


def _deal_line(crm: CRM, d: dict) -> str:
    co = crm.company(d["company_id"])["name"]
    owner = crm.rep(d["owner"])["name"]
    return f"{d['id']} | {d['name']} | {co} | {d['stage']} | {money(d['amount_usd'])} | closes {d['close_date']} | {owner}"


_WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _relative(today, text: str):
    """Resolve the few relative phrases people use for due dates; None if not one of them."""
    t = " ".join(str(text).lower().replace(",", " ").split())
    if t == "today":
        return today
    if t == "tomorrow":
        return today + dt.timedelta(days=1)
    m = re.fullmatch(r"in (\d+|one|two|three) (day|days|week|weeks)", t)
    if m:
        n = {"one": 1, "two": 2, "three": 3}.get(m.group(1)) or int(m.group(1))
        return today + dt.timedelta(days=n * (7 if m.group(2).startswith("week") else 1))
    m = re.fullmatch(r"(this|next) (\w+)", t)
    if m and m.group(2) in _WEEKDAYS:
        ahead = (_WEEKDAYS.index(m.group(2)) - today.weekday()) % 7 or 7
        first = today + dt.timedelta(days=ahead)
        if m.group(1) == "this":
            return first
        raise ToolError(f"'{text}' is ambiguous: it could mean {first} or {first + dt.timedelta(days=7)}. "
                        "Ask the user or pass the exact date (YYYY-MM-DD).")
    return None


def _date_arg(crm: CRM, value, field: str):
    if value in (None, ""):
        return None
    d = parse_date(value) or _relative(crm.today, value)
    if d is None:
        t = crm.today
        raise ToolError(f"{field} must be YYYY-MM-DD or a phrase like 'tomorrow', 'in 3 days', 'this friday'; "
                        f"got '{value}'. Today is {t.isoformat()} ({t.strftime('%A')}).")
    return d


# ---------------------------------------------------------------- the tools

def call(crm: CRM, name: str, args: dict) -> str:
    a = {k: v for k, v in (args or {}).items() if v not in (None, "")}
    fn = _IMPL.get(name)
    if fn is None:
        raise ToolError(f"Unknown tool '{name}'. Available: {', '.join(t['name'] for t in TOOLS)}.")
    return fn(crm, a)


def find_contacts(crm: CRM, a: dict) -> str:
    if not any(k in a for k in ("name", "company", "title")):
        raise ToolError("Give at least one of name, company or title, e.g. crm_find_contacts(name='Dana Lee').")
    limit = max(1, min(int(a.get("limit", 5) or 5), 20))
    people = crm.table("contacts")
    if "company" in a:
        co = _company(crm, a["company"])
        people = [p for p in people if p["company_id"] == co["id"]]
    if "title" in a:
        words = str(a["title"]).lower().split()
        people = [p for p in people if all(w in p["title"].lower() for w in words)] or \
                 [p for s, p in fuzzy(people, a["title"], keys=("title",), cutoff=0.5)]
    if "name" in a:
        ranked = fuzzy(people, a["name"], keys=("name", "email"))
        if ranked and ranked[0][0] >= 0.9:
            ranked = [r for r in ranked if r[0] >= 0.9]
        people = [p for _, p in ranked]
    if not people:
        tried = ", ".join(f"{k}='{v}'" for k, v in a.items() if k != "limit")
        for k in ("name", "title"):  # a company name in the wrong field is the most common mix-up
            if k in a and fuzzy(crm.table("companies"), a[k], keys=("name", "domain"), cutoff=0.85):
                raise ToolError(f"No contacts match {tried}. '{a[k]}' is a company: pass it as company='{a[k]}'.")
        if "name" in a and any(w in p["title"].lower() for p in crm.table("contacts") for w in str(a["name"]).lower().split()):
            raise ToolError(f"No contacts match {tried}. '{a['name']}' looks like a job title: pass it as title='{a['name']}'.")
        near = fuzzy(crm.table("contacts"), a.get("name", a.get("title", "")), keys=("name", "title"), cutoff=0.5)[:3]
        hint = "; ".join(f"{p['name']} ({crm.company(p['company_id'])['name']})" for _, p in near)
        raise ToolError(f"No contacts match {tried}" + (f". Closest: {hint}." if hint else ". Try fewer filters."))
    lines = [f"{p['id']} | {p['name']} | {p['title']} | {crm.company(p['company_id'])['name']} | {p['email']} | {p['phone']}"
             for p in people[:limit]]
    if len(people) > limit:
        lines.append(f"...and {len(people) - limit} more; add company= or title= to narrow.")
    return "\n".join(lines)


def get_account(crm: CRM, a: dict) -> str:
    if "company" not in a:
        raise ToolError("company is required, e.g. crm_get_account(company='Globex').")
    co = _company(crm, a["company"])
    owner = crm.rep(co["owner"])["name"]
    people = [p for p in crm.table("contacts") if p["company_id"] == co["id"]]
    deals = [d for d in crm.table("deals") if d["company_id"] == co["id"]]
    open_d = sorted((d for d in deals if d["stage"] in OPEN_STAGES), key=lambda d: -d["amount_usd"])
    closed = [d for d in deals if d["stage"] not in OPEN_STAGES]
    notes = sorted((n for n in crm.table("notes") if n["about_id"] == co["id"]), key=lambda n: n["date"])[-2:]
    out = [f"{co['name']} ({co['id']}, {co['domain']}) | {co['industry']} | {co['tier']} | owner {owner}",
           "Contacts: " + "; ".join(f"{p['name']} - {p['title']}" for p in people),
           f"Open deals ({len(open_d)}, total {money(sum(d['amount_usd'] for d in open_d))}):"]
    out += [f"  {d['id']} | {d['name']} | {d['stage']} | {money(d['amount_usd'])} | closes {d['close_date']}" for d in open_d]
    if closed:
        out.append("Closed: " + "; ".join(f"{d['name']} ({d['stage']})" for d in closed))
    if notes:
        out.append("Latest notes: " + " | ".join(f"{n['date']}: {n['text']}" for n in notes))
    return "\n".join(out)


def find_deals(crm: CRM, a: dict) -> str:
    deals = crm.table("deals")
    stage = a.get("stage", "open")
    if stage not in ["open"] + STAGES:
        raise ToolError(f"stage must be 'open' or one of: {STAGE_HELP}. Got '{stage}'.")
    deals = [d for d in deals if (d["stage"] in OPEN_STAGES if stage == "open" else d["stage"] == stage)]
    if "company" in a:
        co = _company(crm, a["company"])
        deals = [d for d in deals if d["company_id"] == co["id"]]
    if "owner" in a:
        rep = _rep(crm, a["owner"])
        deals = [d for d in deals if d["owner"] == rep["id"]]
    lo, hi = _date_arg(crm, a.get("closing_from"), "closing_from"), _date_arg(crm, a.get("closing_to"), "closing_to")
    if lo:
        deals = [d for d in deals if d["close_date"] >= lo.isoformat()]
    if hi:
        deals = [d for d in deals if d["close_date"] <= hi.isoformat()]
    sort = a.get("sort", "amount_desc")
    if sort not in ("amount_desc", "close_date"):
        raise ToolError("sort must be amount_desc or close_date.")
    deals = sorted(deals, key=(lambda d: -d["amount_usd"]) if sort == "amount_desc" else (lambda d: d["close_date"]))
    limit = max(1, min(int(a.get("limit", 10) or 10), 25))
    filters = ", ".join(f"{k}={v}" for k, v in a.items() if k not in ("limit", "sort")) or "stage=open"
    if not deals:
        return f"No deals match ({filters}). Try stage='open' or remove a filter."
    head = f"{len(deals)} deals match ({filters}), total {money(sum(d['amount_usd'] for d in deals))}:"
    lines = [head] + [_deal_line(crm, d) for d in deals[:limit]]
    if len(deals) > limit:
        lines.append(f"...{len(deals) - limit} more not shown; raise limit or add filters.")
    return "\n".join(lines)


def update_deal_stage(crm: CRM, a: dict) -> str:
    if "deal" not in a or "stage" not in a:
        raise ToolError("Both deal and stage are required, e.g. crm_update_deal_stage(deal='dl_305', stage='negotiation').")
    stage = str(a["stage"]).strip().lower()
    stage = {"won": "closed_won", "lost": "closed_lost"}.get(stage, stage)
    if stage not in STAGES:
        raise ToolError(f"stage must be one of: {STAGE_HELP}. Got '{a['stage']}'.")
    d = _deal(crm, a["deal"])
    old = d["stage"]
    if old == stage:
        return f"{d['id']} {d['name']} is already in {stage}. Nothing changed."
    crm.set_field(d["id"], "stage", stage)
    return f"Updated {d['id']} {d['name']}: {old} -> {stage}."


def add_note(crm: CRM, a: dict) -> str:
    missing = [k for k in ("about", "name", "text") if k not in a]
    if missing:
        raise ToolError(f"Missing {', '.join(missing)}. Example: crm_add_note(about='company', name='Globex', text='...').")
    rec = _target(crm, str(a["about"]).lower(), a["name"])
    n = crm.add("notes", {"about": a["about"].lower(), "about_id": rec["id"], "text": str(a["text"]), "date": crm.data["today"]})
    return f"Added note {n['id']} to {a['about']} {rec['name']} ({rec['id']})."


def create_task(crm: CRM, a: dict) -> str:
    if "title" not in a or "due_date" not in a:
        raise ToolError("title and due_date (YYYY-MM-DD) are required.")
    due = _date_arg(crm, a["due_date"], "due_date")
    if due < crm.today:
        raise ToolError(f"due_date {due} is in the past (today is {crm.today}). Pick today or later.")
    rep = _rep(crm, a.get("assignee"))
    related = None
    if "related_to" in a:
        q = a["related_to"]
        rec = crm.by_id(str(q).strip())
        if rec is None:
            for about in ("contact", "deal", "company"):
                try:
                    rec = _target(crm, about, q)
                    break
                except ToolError:
                    continue
        if rec is None:
            raise ToolError(f"related_to '{q}' matches no contact, company or deal. Leave it out or use crm_find_contacts first.")
        related = rec["id"]
    t = crm.add("tasks", {"title": str(a["title"]), "assignee": rep["id"], "due_date": due.isoformat(),
                          "related_id": related, "done": False})
    rel = f", linked to {crm.by_id(related)['name']} ({related})" if related else ""
    return f"Created task {t['id']} for {rep['name']}, due {due} ({due.strftime('%A')}){rel}."


_IMPL = {
    "crm_find_contacts": find_contacts,
    "crm_get_account": get_account,
    "crm_find_deals": find_deals,
    "crm_update_deal_stage": update_deal_stage,
    "crm_add_note": add_note,
    "crm_create_task": create_task,
}
