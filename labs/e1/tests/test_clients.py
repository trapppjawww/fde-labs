"""Helpdesk and CRM clients against the real behaviour (not the docs)."""

from __future__ import annotations

import unittest

from _base import WorldCase, connector
from mocks import data


class ClientsTest(WorldCase):
    def test_iter_tickets_gets_every_ticket_once(self):
        w = self.world([{"service": "helpdesk", "match": "GET /api/v2/tickets.json", "nth": [2], "fault": "429",
                         "retry_after": 1}])
        hd, _ = self.clients(w)
        ids = [t["id"] for t in hd.iter_tickets()]
        self.assertEqual(sorted(ids), sorted(t["id"] for t in data.TICKETS), "use cursor pagination: page[size] + links.next")
        self.assertEqual(len(ids), len(set(ids)))

    def test_get_user_and_set_external_id(self):
        w = self.world()
        hd, _ = self.clients(w)
        self.assertEqual(hd.get_user(9002)["email"], "raj.patel@globex.example")
        hd.set_external_id(103, "500A00000000099")
        t = next(t for t in w.state()["helpdesk"]["tickets"] if t["id"] == 103)
        self.assertEqual(t["external_id"], "500A00000000099")

    def test_expired_token_is_refreshed_once(self):
        w = self.world([{"service": "crm", "match": "GET /services/data", "nth": [2], "fault": "expire_token"}])
        _, crm = self.clients(w)
        self.assertEqual(crm.account_by_domain("initech.example")["Name"], "Initech")
        self.assertEqual(crm.account_by_domain("globex.example")["Name"], "Globex Corporation")
        self.assertEqual(w.state()["token_requests"], 2, "one token, then exactly one refresh after the 401")

    def test_token_is_reused(self):
        w = self.world()
        _, crm = self.clients(w)
        for d in ("initech.example", "globex.example", "hooli.example"):
            crm.account_by_domain(d)
        self.assertEqual(w.state()["token_requests"], 1, "fetch the token once and reuse it until it expires")

    def test_bad_credentials_fail_fast(self):
        w = self.world()
        crm = connector.CrmClient(w.crm_url, "nope", "nope", timeout=0.3, sleep=lambda s: None)
        with self.assertRaises(connector.ApiError) as cm:
            crm.account_by_domain("initech.example")
        self.assertEqual(cm.exception.status, 400)
        self.assertLessEqual(w.state()["token_requests"], 2)

    def test_account_lookup(self):
        w = self.world()
        _, crm = self.clients(w)
        self.assertEqual(crm.account_by_domain("umbrella.example")["Id"], "001A00000000003")
        self.assertIsNone(crm.account_by_domain("nocrm.example"))

    def test_upsert_returns_id_and_does_not_duplicate(self):
        w = self.world()
        _, crm = self.clients(w)
        a = crm.upsert_contact("raj.patel@globex.example", "Raj", "Patel", "001A00000000002")
        b = crm.upsert_contact("raj.patel@globex.example", "Raj", "Patel", "001A00000000002")
        self.assertEqual(a["id"], b["id"])
        c = crm.upsert_case(103, {"Subject": "API returns 500 on export", "Priority": "High", "Status": "New",
                                  "Origin": "Helpdesk", "AccountId": "001A00000000003", "ContactId": a["id"]})
        self.assertTrue(c["id"].startswith("500"))
        self.assertEqual(sum(1 for x in w.state()["crm"]["Contact"] if x.get("Email__c") == "raj.patel@globex.example"), 1)


if __name__ == "__main__":
    unittest.main()
