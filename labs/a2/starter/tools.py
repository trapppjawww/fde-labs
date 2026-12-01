"""YOUR tool set. Replace bad_tools.py's 15 endpoint wrappers with a few workflow-shaped tools.

The agent must be able to do everything the bad set allows (look people up, see an account,
search the pipeline, change a deal's stage, write a note, create a task), with fewer, clearer tools.

Rules the tests check (tests/test_tools_contract.py):
  * 3 to 8 tools, named crm_<verb>_<thing> in snake_case
  * every tool and every parameter has a description; stages are an enum; dates say YYYY-MM-DD
  * no tool crashes on bad input: raise ToolError with a message that says what to do next
  * results stay short (under 2,500 characters) and the definitions stay under ~1,500 tokens

Then fill in tool_review.md (what happened to each of the 15 bad tools, and why), and measure:
  LAB_PROVIDER=ollama LAB_MODEL=qwen2.5:3b python eval.py --tasks holdout

The helpers in crm.py (fuzzy, money, parse_date, CRM.set_field / CRM.add) are yours to use.
One tool is done for you as a worked example.
"""

from __future__ import annotations

from crm import CRM, OPEN_STAGES, STAGES, ToolError, fuzzy, money, parse_date  # noqa: F401

TOOLS = [
    {
        "name": "crm_find_contacts",
        "description": (
            "Find people in the CRM by name, company and/or job title. Spelling can be approximate. "
            "Returns one line per person: id | name | title | company | email | phone."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Full or partial person name, e.g. 'Dana Lee'."},
                "company": {"type": "string", "description": "Company name or domain, e.g. 'Globex'."},
                "title": {"type": "string", "description": "Words from the job title, e.g. 'CTO'."},
                "limit": {"type": "integer", "description": "Max people to return (default 5)."},
            },
        },
    },
    # TODO: an account overview (one call that answers most questions about a company)
    # TODO: a deal search with filters, a sort, and totals over all matches
    # TODO: change a deal's stage (enum!), found by name or id
    # TODO: add a note to a contact, company or deal
    # TODO: create a task with a due date the model can't get wrong
]


def call(crm: CRM, name: str, args: dict) -> str:
    """Run one tool. Raise ToolError for anything the caller can fix."""
    a = {k: v for k, v in (args or {}).items() if v not in (None, "")}
    if name == "crm_find_contacts":
        return find_contacts(crm, a)
    raise ToolError(f"Unknown tool '{name}'. Available: {', '.join(t['name'] for t in TOOLS)}.")


def find_contacts(crm: CRM, a: dict) -> str:
    if not any(k in a for k in ("name", "company", "title")):
        raise ToolError("Give at least one of name, company or title, e.g. crm_find_contacts(name='Dana Lee').")
    limit = max(1, min(int(a.get("limit", 5) or 5), 20))
    people = crm.table("contacts")
    if "company" in a:
        hits = fuzzy(crm.table("companies"), a["company"], keys=("name", "domain"))
        if not hits:
            raise ToolError(f"No company matches '{a['company']}'. Companies: "
                            + ", ".join(c["name"] for c in crm.table("companies")) + ".")
        people = [p for p in people if p["company_id"] == hits[0][1]["id"]]
    if "title" in a:
        people = [p for p in people if all(w in p["title"].lower() for w in str(a["title"]).lower().split())]
    if "name" in a:
        people = [p for _, p in fuzzy(people, a["name"], keys=("name", "email"))]
    if not people:
        raise ToolError("No contacts match " + ", ".join(f"{k}='{v}'" for k, v in a.items() if k != "limit")
                        + ". Try fewer filters or a shorter name.")
    lines = [f"{p['id']} | {p['name']} | {p['title']} | {crm.company(p['company_id'])['name']} | {p['email']} | {p['phone']}"
             for p in people[:limit]]
    if len(people) > limit:
        lines.append(f"...and {len(people) - limit} more; add company= or title= to narrow.")
    return "\n".join(lines)
