from __future__ import annotations

import unittest

from tokens import count_messages, count_tokens


class TokenTest(unittest.TestCase):
    def test_four_characters_make_one_lab_token(self):
        self.assertEqual(count_tokens(""), 0)
        self.assertEqual(count_tokens("abcd"), 1)
        self.assertEqual(count_tokens("abcde"), 2)

    def test_message_count_sums_roles_and_content(self):
        n = count_messages([{"role": "user", "content": "abcd"}])
        self.assertEqual(n, count_tokens("user") + count_tokens("abcd"))
