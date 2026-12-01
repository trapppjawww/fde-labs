"""Writes data/crm.json, the lab's small fictional CRM. Run once; the JSON is committed."""
import json
from pathlib import Path

reps = [
    {"id": "u_1", "name": "Sam Ortiz", "email": "sam.ortiz@acme-sales.example"},
    {"id": "u_2", "name": "Mei Tanaka", "email": "mei.tanaka@acme-sales.example"},
    {"id": "u_3", "name": "Luca Bianchi", "email": "luca.bianchi@acme-sales.example"},
]
companies = [
    ("co_101", "Northwind Traders", "northwind.example", "Retail", "u_1", "enterprise"),
    ("co_102", "Globex Corporation", "globex.example", "Manufacturing", "u_2", "enterprise"),
    ("co_103", "Initech", "initech.example", "Software", "u_1", "mid-market"),
    ("co_104", "Umbrella Health", "umbrella-health.example", "Healthcare", "u_3", "enterprise"),
    ("co_105", "Hooli Analytics", "hooli.example", "Software", "u_2", "mid-market"),
    ("co_106", "Stark Logistics", "stark-logistics.example", "Logistics", "u_3", "mid-market"),
    ("co_107", "Wayne Foods", "waynefoods.example", "Food & Beverage", "u_1", "smb"),
    ("co_108", "Pied Piper", "piedpiper.example", "Software", "u_2", "smb"),
]
contacts = [
    ("ct_201", "Priya Raman", "VP Operations", "co_101"),
    ("ct_202", "John Smith", "IT Director", "co_101"),
    ("ct_203", "Dana Lee", "Head of Procurement", "co_102"),
    ("ct_204", "Marcus Webb", "CFO", "co_102"),
    ("ct_205", "Elena Petrova", "CTO", "co_103"),
    ("ct_206", "Tom Becker", "Engineering Manager", "co_103"),
    ("ct_207", "Aisha Khan", "Chief Medical Officer", "co_104"),
    ("ct_208", "Rafael Gomez", "IT Security Lead", "co_104"),
    ("ct_209", "Grace Chen", "Data Platform Lead", "co_105"),
    ("ct_210", "Omar Haddad", "COO", "co_106"),
    ("ct_211", "Lena Fischer", "Fleet Manager", "co_106"),
    ("ct_212", "Bruce Kim", "Owner", "co_107"),
    ("ct_213", "Nina Rossi", "Office Manager", "co_107"),
    ("ct_214", "Richard Hall", "CEO", "co_108"),
    ("ct_215", "Jon Smithers", "Procurement Analyst", "co_102"),
    ("ct_216", "Sofia Alvarez", "VP Finance", "co_105"),
    ("ct_217", "Ken Watanabe", "Warehouse Director", "co_101"),
    ("ct_218", "Hannah Moore", "Compliance Officer", "co_104"),
]
deals = [
    ("dl_301", "Northwind POS rollout", "co_101", 120000, "negotiation", "u_1", "2026-12-18"),
    ("dl_302", "Northwind warehouse sensors", "co_101", 45000, "qualified", "u_1", "2027-02-10"),
    ("dl_303", "Globex expansion", "co_102", 85000, "proposal", "u_2", "2026-12-11"),
    ("dl_304", "Globex support renewal", "co_102", 30000, "negotiation", "u_2", "2026-12-31"),
    ("dl_305", "Initech renewal", "co_103", 24000, "proposal", "u_1", "2026-12-05"),
    ("dl_306", "Initech data migration", "co_103", 60000, "prospecting", "u_1", "2027-03-01"),
    ("dl_307", "Umbrella patient portal", "co_104", 210000, "qualified", "u_3", "2027-01-20"),
    ("dl_308", "Umbrella security audit", "co_104", 38000, "closed_won", "u_3", "2026-10-15"),
    ("dl_309", "Hooli dashboard pilot", "co_105", 18000, "proposal", "u_2", "2026-12-15"),
    ("dl_310", "Hooli enterprise upgrade", "co_105", 95000, "prospecting", "u_2", "2027-04-30"),
    ("dl_311", "Stark route optimizer", "co_106", 72000, "negotiation", "u_3", "2026-12-22"),
    ("dl_312", "Stark fleet tracking", "co_106", 41000, "closed_lost", "u_3", "2026-09-30"),
    ("dl_313", "Wayne Foods ordering app", "co_107", 15000, "qualified", "u_1", "2026-12-09"),
    ("dl_314", "Pied Piper compression license", "co_108", 52000, "proposal", "u_2", "2027-01-08"),
    ("dl_315", "Northwind loyalty program", "co_101", 66000, "prospecting", "u_1", "2027-05-15"),
    ("dl_316", "Globex training package", "co_102", 12000, "qualified", "u_2", "2026-12-20"),
]
notes = [
    {"id": "nt_401", "about": "company", "about_id": "co_101", "text": "Priya wants the POS pilot live before the holiday freeze.", "date": "2026-11-20"},
    {"id": "nt_402", "about": "deal", "about_id": "dl_303", "text": "Dana asked for a 3-year price lock.", "date": "2026-11-24"},
    {"id": "nt_403", "about": "contact", "about_id": "ct_205", "text": "Elena prefers email over calls.", "date": "2026-11-18"},
    {"id": "nt_404", "about": "company", "about_id": "co_104", "text": "Procurement requires a security review for every vendor.", "date": "2026-11-10"},
]
tasks = [
    {"id": "tk_501", "title": "Send Globex revised quote", "assignee": "u_2", "due_date": "2026-12-02", "related_id": "dl_303", "done": False},
    {"id": "tk_502", "title": "Book Initech renewal call", "assignee": "u_1", "due_date": "2026-12-01", "related_id": "dl_305", "done": False},
]


def slug(name):
    return name.lower().replace(" ", ".")


crm = {
    "today": "2026-11-30",
    "me": "u_1",
    "reps": reps,
    "companies": [dict(zip(("id", "name", "domain", "industry", "owner", "tier"), c)) for c in companies],
    "contacts": [],
    "deals": [dict(zip(("id", "name", "company_id", "amount_usd", "stage", "owner", "close_date"), d)) for d in deals],
    "notes": notes,
    "tasks": tasks,
}
domains = {c[0]: c[2] for c in companies}
for cid, name, title, co in contacts:
    crm["contacts"].append({"id": cid, "name": name, "title": title, "company_id": co,
                            "email": f"{slug(name)}@{domains[co]}", "phone": f"+1-555-01{cid[-2:]}"})
Path(__file__).with_name("crm.json").write_text(json.dumps(crm, indent=1) + "\n")
print("wrote crm.json:", {k: len(v) for k, v in crm.items() if isinstance(v, list)})
