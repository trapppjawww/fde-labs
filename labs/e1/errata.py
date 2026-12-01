"""Grade docs_errata.md: at least four filled rows that cover the four real differences."""

from __future__ import annotations

from pathlib import Path

TOPICS = {
    "helpdesk pagination (cursor: page[size], links.next, meta.has_more)": ("page[size]", "links.next", "has_more", "cursor"),
    "ticket requester (requester_id + users endpoint)": ("requester_id",),
    "CRM account external ID field (Email_Domain__c)": ("email_domain__c",),
    "CRM upsert response (201/200 with id, not 204)": ("201",),
}


def problems(path: Path) -> list[str]:
    if not path.is_file():
        return [f"missing {path.name}"]
    rows = [ln for ln in path.read_text(encoding="utf-8").splitlines()
            if ln.strip().startswith("|") and not set(ln.replace("|", "").strip()) <= set("-: ")]
    rows = [r for r in rows[1:] if "TODO" not in r and len([c for c in r.split("|") if c.strip()]) >= 3]
    out = [] if len(rows) >= 4 else [f"{len(rows)} filled row(s); need at least 4"]
    text = " ".join(rows).lower()
    out += [f"no row covers {name}" for name, keys in TOPICS.items() if not any(k in text for k in keys)]
    return out
