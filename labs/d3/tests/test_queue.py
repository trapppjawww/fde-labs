from __future__ import annotations

import unittest

from tests._base import is_solution, load_mod


class QueueTest(unittest.TestCase):
    def test_retries_then_fallback(self):
        q = load_mod("queue").JobQueue()
        jid = q.enqueue({"n": 0})
        state = {"n": 0}

        def flaky(_payload):
            state["n"] += 1
            if state["n"] < 3:
                raise RuntimeError("flaky")
            return "ok"

        job = q.run(jid, flaky, retries=3, fallback=lambda p: "fallback")
        if is_solution():
            self.assertEqual(job["status"], "done")
            self.assertEqual(job["result"], "ok")
            self.assertEqual(job["attempts"], 3)
        else:
            self.assertEqual(job["status"], "failed")
            self.assertEqual(job["attempts"], 1)

    def test_fallback_after_exhausted_retries(self):
        if not is_solution():
            self.skipTest("starter does not call fallback")
        q = load_mod("queue").JobQueue()
        jid = q.enqueue({"x": 1})
        job = q.run(jid, lambda p: (_ for _ in ()).throw(RuntimeError("down")), retries=2, fallback=lambda p: "fb")
        self.assertEqual(job["status"], "done")
        self.assertEqual(job["result"], "fb")
        self.assertTrue(job.get("fallback"))
        self.assertEqual(job["attempts"], 2)


if __name__ == "__main__":
    unittest.main()
