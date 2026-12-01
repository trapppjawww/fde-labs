"""HttpClient: timeouts, safe retries, Retry-After, backoff, foreign hosts, secrets. All local, $0."""

from __future__ import annotations

import unittest

from _base import WorldCase, connector

T = "/api/v2/tickets.json"


class HttpClientTest(WorldCase):
    def h(self, w, **kw):
        tok = w.creds["helpdesk_token"]
        return self.http(w, auth=lambda: {"Authorization": f"Bearer {tok}"}, **kw)

    def test_get_retries_after_503(self):
        w = self.world([{"service": "helpdesk", "match": f"GET {T}", "nth": [1], "fault": "503"}])
        r = self.h(w).request("GET", T, params={"page[size]": 5})
        self.assertEqual(r.status, 200)
        self.assertEqual(len(r.data["tickets"]), 5)
        self.assertEqual(len(self.seen(w, "GET", T)), 2)

    def test_429_waits_exactly_retry_after(self):
        w = self.world([{"service": "helpdesk", "match": f"GET {T}", "nth": [1, 2], "fault": "429", "retry_after": 3}])
        self.h(w).request("GET", T, params={"page[size]": 5})
        self.assertEqual(self.sleeps, [3, 3], "wait the Retry-After seconds the server sent, each time")

    def test_timeout_then_retry(self):
        w = self.world([{"service": "helpdesk", "match": f"GET {T}", "nth": [1], "fault": "slow", "delay": 0.8}])
        r = self.h(w, timeout=0.3).request("GET", T, params={"page[size]": 5})
        self.assertEqual(r.status, 200)

    def test_post_create_is_not_retried(self):
        w = self.world([{"service": "helpdesk", "match": "POST /api", "fault": "503"}])
        with self.assertRaises(connector.ApiError) as cm:
            self.h(w).request("POST", "/api/v2/tickets.json", json_body={"ticket": {"subject": "x"}})
        self.assertEqual(cm.exception.status, 503)
        self.assertEqual(len(self.seen(w, "POST", "/api")), 1, "a plain POST may have created something: don't resend it")

    def test_post_with_idempotency_key_is_retried(self):
        w = self.world([{"service": "helpdesk", "match": "POST /api", "nth": [1], "fault": "503"}])
        with self.assertRaises(connector.ApiError) as cm:  # the mock helpdesk has no create endpoint: 404 after the retry
            self.h(w).request("POST", "/api/v2/tickets.json", json_body={"ticket": {"subject": "x"}},
                              headers={"Idempotency-Key": "sync-123"})
        self.assertEqual(cm.exception.status, 404)
        self.assertEqual(len(self.seen(w, "POST", "/api")), 2)

    def test_4xx_is_not_retried_and_keeps_the_server_message(self):
        w = self.world()
        with self.assertRaises(connector.ApiError) as cm:
            self.h(w).request("GET", "/api/v2/users/424242.json")
        e = cm.exception
        self.assertEqual((e.status, e.code), (404, "RecordNotFound"))
        self.assertEqual(len(self.seen(w, "GET", "/api/v2/users")), 1)

    def test_gives_up_after_max_attempts(self):
        w = self.world([{"service": "helpdesk", "match": f"GET {T}", "fault": "503"}])
        with self.assertRaises(connector.ApiError) as cm:
            self.h(w, max_attempts=4).request("GET", T, params={"page[size]": 5})
        self.assertEqual(cm.exception.status, 503)
        self.assertEqual(len(self.seen(w, "GET", T)), 4)
        self.assertEqual(len(self.sleeps), 3)

    def test_backoff_is_capped_exponential_with_jitter(self):
        w = self.world([{"service": "helpdesk", "match": f"GET {T}", "fault": "503"}])
        with self.assertRaises(connector.ApiError):
            self.h(w, max_attempts=6, base_delay=0.5, max_delay=2.0).request("GET", T, params={"page[size]": 5})
        self.assertEqual(len(self.sleeps), 5)
        for i, s in enumerate(self.sleeps, 1):
            self.assertGreaterEqual(s, 0)
            self.assertLessEqual(s, min(2.0, 0.5 * 2 ** (i - 1)) + 1e-9, f"wait {i} too long: {self.sleeps}")
        self.assertGreater(len(set(self.sleeps)), 1, "add jitter so many clients don't retry in lockstep")

    def test_refuses_foreign_host(self):
        w = self.world()
        with self.assertRaises(connector.ApiError):
            self.h(w).request("GET", w.foreign_url + "/api/v2/tickets.json")
        self.assertEqual(w.state()["foreign_hits"], 0, "never send our token to another host")

    def test_no_secrets_in_logs_or_errors(self):
        w = self.world([{"service": "crm", "match": "GET /services", "nth": [1], "fault": "503"}])
        hd, crm = self.clients(w)
        crm.account_by_domain("initech.example")
        with self.assertRaises(connector.ApiError) as cm:
            connector.CrmClient(w.crm_url, w.creds["crm_client_id"], "wrong-" + w.creds["crm_client_secret"],
                                timeout=0.3, sleep=lambda s: None).account_by_domain("initech.example")
        blob = " ".join(map(str, self.log)) + str(cm.exception) + repr(hd) + repr(crm)
        for name, secret in w.creds.items():
            if name != "crm_client_id":
                self.assertNotIn(secret[3:], blob, f"{name} leaked into a log line, an error or a repr")
        self.assertTrue(self.log, "log each attempt (method, url, status) so failures can be debugged")


if __name__ == "__main__":
    unittest.main()
