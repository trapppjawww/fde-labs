"""The deliberately bad 15-tool CRM tool set you start from. DO NOT copy its habits.

Every flaw here is common in real tool sets that wrap an API one endpoint at a time:
vague and overlapping names, internal IDs the model can't know, free-text values that
should be enums, relative dates stored as typed, full-record dumps, pages with no
"next" signal, and error codes that say nothing about what to do next.
It works: a careful caller can finish every task with it. It just makes that hard.
"""

from __future__ import annotations

import json

from crm import CRM, ToolError


def _s(**props):
    return {"type": "object", "properties": {k: {"type": v} for k, v in props.items()}, "required": list(props)}


TOOLS = [
    {"name": "get", "description": "Get object.", "parameters": _s(id="string")},
    {"name": "search", "description": "Search.", "parameters": _s(q="string")},
    {"name": "contact_lookup_v2", "description": "Lookup v2 (use this not v1).", "parameters": _s(email="string")},
    {"name": "list_all_contacts", "description": "Lists contacts.", "parameters": {"type": "object", "properties": {}}},
    {"name": "getCompany", "description": "Company.", "parameters": _s(cid="string")},
    {"name": "company_details_full", "description": "Full details. include=flags", "parameters": _s(cid="string", include="string")},
    {"name": "list_deals", "description": "Deals.", "parameters": _s(page="integer")},
    {"name": "deal_info", "description": "Deal info.", "parameters": _s(deal="string")},
    {"name": "upd_deal_stage", "description": "Updates stage.", "parameters": _s(deal="string", stage="string")},
    {"name": "update", "description": "Generic update.", "parameters": _s(object_type="string", id="string", field="string", value="string")},
    {"name": "add_note_to_thing", "description": "Adds note. type: 1,2,3", "parameters": _s(thing_id="string", txt="string", type="integer")},
    {"name": "create_task", "description": "Make task.", "parameters": _s(title="string", who="string", due="string")},
    {"name": "find_tasks", "description": "Tasks.", "parameters": _s(user="string")},
    {"name": "query", "description": "Run query on CRM db.", "parameters": _s(sql="string")},
    {"name": "user_info", "description": "User.", "parameters": _s(uid="string")},
]

PAGE = 4
_TABLES = {"contacts", "companies", "deals", "notes", "tasks", "reps"}


def _dump(x) -> str:
    return json.dumps(x)


def call(crm: CRM, name: str, args: dict) -> str:
    a = args or {}
    if name == "get":
        rec = crm.by_id(str(a.get("id", "")))
        if rec is None:
            raise ToolError("Error 17")
        return _dump(rec)
    if name == "search":
        q = str(a.get("q", ""))
        return _dump([c["id"] for c in crm.table("contacts") if q and q in c["name"]])  # case-sensitive, ids only
    if name == "contact_lookup_v2":
        hit = [c for c in crm.table("contacts") if c["email"] == a.get("email")]
        if not hit:
            raise ToolError("ERR_NOT_FOUND")
        return _dump(hit[0])
    if name == "list_all_contacts":
        return _dump(crm.table("contacts"))
    if name == "getCompany":
        co = crm.company(str(a.get("cid", "")))
        if co is None:
            raise ToolError("Error 17")
        return _dump(co)
    if name == "company_details_full":
        co = crm.company(str(a.get("cid", "")))
        if co is None:
            raise ToolError("Error 17")
        inc = str(a.get("include", ""))
        out = dict(co)
        if "c" in inc:
            out["contacts"] = [c for c in crm.table("contacts") if c["company_id"] == co["id"]]
        if "d" in inc:
            out["deals"] = [d for d in crm.table("deals") if d["company_id"] == co["id"]]
        if "n" in inc:
            out["notes"] = [n for n in crm.table("notes") if n["about_id"] == co["id"]]
        return _dump(out)
    if name == "list_deals":
        try:
            p = int(a.get("page", 0))
        except (TypeError, ValueError):
            raise ToolError("Error 5") from None
        return _dump(crm.table("deals")[p * PAGE:(p + 1) * PAGE])
    if name == "deal_info":
        d = crm.by_id(str(a.get("deal", "")))
        if d is None or not d["id"].startswith("dl_"):
            raise ToolError("Error 17")
        return _dump(d)
    if name == "upd_deal_stage":
        d = crm.by_id(str(a.get("deal", "")))
        if d is None or not d["id"].startswith("dl_"):
            raise ToolError("Error 17")
        crm.set_field(d["id"], "stage", str(a.get("stage", "")))  # any text is accepted
        return "OK"
    if name == "update":
        rec = crm.by_id(str(a.get("id", "")))
        if rec is None or a.get("field") in (None, "id"):
            raise ToolError("Error 3")
        crm.set_field(rec["id"], str(a["field"]), a.get("value"))
        return "OK"
    if name == "add_note_to_thing":
        about = {1: "contact", 2: "company", 3: "deal"}.get(_int(a.get("type")))
        if about is None:
            raise ToolError("Error 9")
        crm.add("notes", {"about": about, "about_id": str(a.get("thing_id", "")), "text": str(a.get("txt", "")),
                          "date": crm.data["today"]})
        return "OK"
    if name == "create_task":
        crm.add("tasks", {"title": str(a.get("title", "")), "assignee": str(a.get("who", "")),
                          "due_date": str(a.get("due", "")), "related_id": None, "done": False})
        return "OK"
    if name == "find_tasks":
        return _dump([t for t in crm.table("tasks") if t["assignee"] == a.get("user")])
    if name == "query":
        sql = " ".join(str(a.get("sql", "")).split())
        parts = sql.lower().rstrip(";").split(" ")
        if len(parts) == 4 and parts[:3] == ["select", "*", "from"] and parts[3] in _TABLES:
            return _dump(crm.table(parts[3]))
        raise ToolError(f"syntax error at or near \"{(sql.split(' ') + [''])[min(len(parts) - 1, 4)]}\"")
    if name == "user_info":
        r = crm.rep(str(a.get("uid", "")))
        if r is None:
            raise ToolError("Error 17")
        return _dump(r)
    raise ToolError(f"unknown tool {name}")


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None
