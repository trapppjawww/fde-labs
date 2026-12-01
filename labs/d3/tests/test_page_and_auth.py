from __future__ import annotations

import unittest

from config import client_leaks
from tests._base import is_solution, load_mod


class PageAuthTest(unittest.TestCase):
    def test_page_keys(self):
        html = load_mod("page").render()
        leaks = client_leaks(html)
        if is_solution():
            self.assertEqual(leaks, [])
            self.assertIn("/v1/ask", html)
        else:
            self.assertTrue(leaks)

    def test_webhook_secret_stays_on_the_host(self):
        auth = load_mod("auth")
        if is_solution():
            self.assertFalse(auth.webhook_allowed("", "secret"))
            self.assertFalse(auth.webhook_allowed("nope", "secret"))
            self.assertTrue(auth.webhook_allowed("secret", "secret"))
            self.assertFalse(auth.webhook_allowed("secret", ""))
        else:
            self.assertTrue(auth.webhook_allowed("", "secret"))


if __name__ == "__main__":
    unittest.main()
