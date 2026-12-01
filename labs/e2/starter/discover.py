"""The starter skips discovery and trusts the customer's README."""


def infer_type(values):
    return "string"


def profile_table(rows):
    return {"rows": len(rows or []), "columns": {}}


def profile_dump(extracted):
    return {"crm": profile_table(extracted.get("crm") or []), "orders": {"rows": 0, "columns": {}},
            "invoices": {"rows": 0, "columns": {}}, "mail": {"messages": 0}, "notes": [], "surprises": []}
