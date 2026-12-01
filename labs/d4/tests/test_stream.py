from __future__ import annotations

import unittest

from stream import stream_text


class StreamTests(unittest.TestCase):
    def test_ttfb_is_less_than_total_when_chunks_are_delayed(self):
        text, ttfb, total = stream_text("hello world, this is a stream", chunk=8, delay_ms=8)
        self.assertEqual(text, "hello world, this is a stream")
        self.assertGreater(total, ttfb)
        # first chunk after one 8ms sleep; more chunks after that
        self.assertGreaterEqual(ttfb, 5)
        self.assertGreaterEqual(total, ttfb + 5)

    def test_empty_is_instant(self):
        text, ttfb, total = stream_text("", delay_ms=20)
        self.assertEqual(text, "")
        self.assertLess(total, 10)
