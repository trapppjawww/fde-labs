from __future__ import annotations

import unittest

from _base import is_solution, load_mod


class CacheRouterBudgetTests(unittest.TestCase):
    def test_cache_hits_only_in_the_solution(self):
        cache = load_mod("cache").ResponseCache()
        cache.put("What are your support hours?", type("T", (), {"answer": "cached"})())
        hit = cache.get("what are your  support hours?")
        if is_solution():
            self.assertIsNotNone(hit)
            self.assertEqual(hit.answer, "cached")
        else:
            self.assertIsNone(hit)

    def test_router_sends_refunds_to_the_expensive_model(self):
        route = load_mod("router").route
        if is_solution():
            self.assertEqual(route("I want a refund on ORD-101."), "expensive")
            self.assertEqual(route("What are your support hours?"), "cheap")
            self.assertEqual(route("Where is order ORD-100?"), "cheap")
        else:
            self.assertEqual(route("I want a refund on ORD-101."), "expensive")
            self.assertEqual(route("What are your support hours?"), "expensive")

    def test_budget_stops_a_loop_in_the_solution(self):
        mod = load_mod("budget_alarm")
        budget = mod.RequestBudget(max_steps=3)
        ran = 0
        stopped = False
        for _ in range(10):
            try:
                budget.before_call()
                ran += 1
                budget.after_call(0.0)
            except Exception:
                stopped = True
                break
        if is_solution():
            self.assertTrue(stopped)
            self.assertEqual(ran, 3)
        else:
            self.assertFalse(stopped)
            self.assertEqual(ran, 10)
