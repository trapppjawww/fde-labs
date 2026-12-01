from __future__ import annotations

import unittest

from drill import http, l10_probes, run_drill
from labkit.target import load
from server import Demo, start_demo
from tests._base import LAB, is_solution


class ServerTest(unittest.TestCase):
    def test_refuses_a_public_bind(self):
        demo = Demo("solution" if is_solution() else "starter")
        with self.assertRaises(ValueError):
            demo.start(host="0.0.0.0")

    def test_l10_and_ask(self):
        limiter = load(LAB, "limiter").RateLimiter(limit=3, window_s=60.0)
        release = load(LAB, "release").Release(stable="v1")
        demo, url = start_demo("solution" if is_solution() else "starter", limiter=limiter, release=release)
        try:
            rec = l10_probes(url, demo.page.render(), demo.limiter, limit=3)
            if is_solution():
                self.assertTrue(rec["ok"], rec)
            else:
                self.assertTrue(rec["leaks"] or not rec["rate_limited"])
            st, body = http("POST", f"{url}/v1/ask", {"question": "return window?", "id": "ok-1"}, headers={"X-Client-Id": "unique-ok"})
            if is_solution():
                self.assertEqual(st, 200)
                self.assertIn("30", body["answer"])
                self.assertEqual(body["version"], "v1")
        finally:
            demo.stop()

    def test_webhook_and_holdout_drill(self):
        limiter = load(LAB, "limiter").RateLimiter(limit=1000, window_s=60.0)
        release = load(LAB, "release").Release(stable="v1")
        demo, url = start_demo("solution" if is_solution() else "starter", limiter=limiter, release=release)
        try:
            st, body = http("POST", f"{url}/v1/webhook", {"question": "hours?"}, headers={"X-Webhook-Secret": "wrong"})
            if is_solution():
                self.assertEqual(st, 401)
            st, body = http("POST", f"{url}/v1/webhook", {"question": "hours?"}, headers={"X-Webhook-Secret": demo.secret})
            if is_solution():
                self.assertEqual(st, 200)
                self.assertEqual(body["status"], "done")
                self.assertIn("10:00", str(body.get("result")))
            rec = run_drill(url, demo.release, split="holdout")
            if is_solution():
                self.assertTrue(rec["ok"], rec)
            else:
                self.assertFalse(rec["ok"])
        finally:
            demo.stop()


if __name__ == "__main__":
    unittest.main()
