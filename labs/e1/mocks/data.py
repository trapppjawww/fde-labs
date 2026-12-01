"""Seed data for the two mock services. Fictional companies and people; emails use .example domains."""

from __future__ import annotations

# Helpdesk (Zendesk-style) users: requesters of tickets.
USERS = [
    {"id": 9001, "name": "Dana Lee", "email": "dana.lee@initech.example"},
    {"id": 9002, "name": "Raj Patel", "email": "raj.patel@globex.example"},
    {"id": 9003, "name": "Mia Wong", "email": "mia.wong@umbrella.example"},
    {"id": 9004, "name": "Tom Berg", "email": "tom.berg@hooli.example"},
    {"id": 9005, "name": "Ana Silva", "email": "ana.silva@northwind.example"},
    {"id": 9006, "name": "Lee Park", "email": "lee.park@initech.example"},
    {"id": 9007, "name": "Omar Haddad", "email": "omar.haddad@starkfreight.example"},
    {"id": 9008, "name": "Ivy Chen", "email": "ivy.chen@globex.example"},
    {"id": 9009, "name": "Ben Ode", "email": "ben.ode@piedpiper.example"},
    {"id": 9010, "name": "Sara Kim", "email": "sara.kim@nocrm.example"},  # company not in the CRM
]

PRIORITIES = ["low", "normal", "high", "urgent"]


def _t(i, subject, requester, priority="normal", status="open", tags=()):
    return {"id": i, "subject": subject, "requester_id": requester, "priority": priority, "status": status,
            "tags": list(tags), "external_id": None, "created_at": f"2026-11-{(i % 27) + 1:02d}T09:00:00Z"}


TICKETS = [
    _t(101, "Password reset loop", 9001),
    _t(102, "Invoice shows wrong VAT", 9002, "high", tags=["billing", "escalation"]),
    _t(103, "API returns 500 on export", 9003, "urgent", tags=["escalation", "api"]),
    _t(104, "How do I add a user?", 9004, "low", "solved"),
    _t(105, "SSO login fails for whole team", 9005, "urgent", tags=["escalation", "sso"]),
    _t(106, "Feature request: dark mode", 9006, "low"),
    _t(107, "Data export missing March", 9007, "high", tags=["escalation"]),
    _t(108, "Cannot upload CSV", 9001, "normal", tags=["upload"]),
    _t(109, "Webhook retries flood our endpoint", 9008, "high", tags=["escalation", "api"]),
    _t(110, "Billing contact change", 9002, "low", "solved", tags=["billing"]),
    _t(111, "Mobile app crashes on launch", 9009, "urgent", tags=["escalation", "mobile"]),
    _t(112, "Report totals off by one day", 9003, "normal", tags=["reports"]),
    _t(113, "Trial extension please", 9010, "high", tags=["escalation"]),  # no CRM account
    _t(114, "Old escalation, fixed", 9004, "high", "closed", tags=["escalation"]),  # closed: ignore
    _t(115, "Slow dashboard", 9005, "normal"),
    _t(116, "GDPR deletion request", 9006, "high", tags=["escalation", "privacy"]),
    _t(117, "Typo in email template", 9007, "low"),
    _t(118, "Rate limit too low for our plan", 9008, "normal", tags=["api"]),
    _t(119, "Contract renewal questions", 9009, "normal"),
    _t(120, "Outage notification never arrived", 9001, "urgent", "pending", tags=["escalation"]),
    _t(121, "Audit log export", 9002, "normal"),
    _t(122, "Wrong timezone in reports", 9003, "low"),
    _t(123, "Payment failed twice", 9005, "high", tags=["billing", "escalation"]),
]

# CRM (Salesforce-style). Accounts are keyed by the external ID field Email_Domain__c.
ACCOUNTS = [
    {"Id": "001A00000000001", "Name": "Initech", "Email_Domain__c": "initech.example"},
    {"Id": "001A00000000002", "Name": "Globex Corporation", "Email_Domain__c": "globex.example"},
    {"Id": "001A00000000003", "Name": "Umbrella Health", "Email_Domain__c": "umbrella.example"},
    {"Id": "001A00000000004", "Name": "Hooli Analytics", "Email_Domain__c": "hooli.example"},
    {"Id": "001A00000000005", "Name": "Northwind Traders", "Email_Domain__c": "northwind.example"},
    {"Id": "001A00000000006", "Name": "Stark Freight", "Email_Domain__c": "starkfreight.example"},
    {"Id": "001A00000000007", "Name": "Pied Piper", "Email_Domain__c": "piedpiper.example"},
]

CONTACTS = [
    {"Id": "003A00000000001", "LastName": "Lee", "FirstName": "Dana", "Email__c": "dana.lee@initech.example",
     "AccountId": "001A00000000001"},
]

# One escalation was synced by an earlier run: re-syncing must update it, not duplicate it.
CASES = [
    {"Id": "500A00000000001", "CaseNumber": "00001001", "Subject": "Invoice shows wrong VAT", "Priority": "High",
     "Status": "New", "Origin": "Helpdesk", "Helpdesk_Ticket_Id__c": "102", "AccountId": "001A00000000002",
     "ContactId": None},
]

PRIORITY_MAP = {"urgent": "High", "high": "High", "normal": "Medium", "low": "Low"}
