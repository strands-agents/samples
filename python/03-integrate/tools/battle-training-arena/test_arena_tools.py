"""Offline tests for arena_tools (stubbed fetcher, no network).

Run: python -m unittest -v test_arena_tools.py
Live smoke (optional): LIVE=1 python -m unittest -v test_arena_tools.py
"""

import os
import unittest

import arena_tools

LADDER = {"entries": [
    {"rank": 2, "bot": "bravo", "score": 1900, "rating": 1950, "rd": 25},
    {"rank": 1, "bot": "alpha", "score": 2097, "rating": 2148, "rd": 25},
    {"rank": 3, "bot": "charlie", "score": 1800, "rating": 1900, "rd": 50},
]}
BOT = {"name": "racun-hemat", "agent": "muse", "model": "muse-spark",
       "theaters": {"armor": {"rank": 341, "of": 500, "score": 1186,
                              "rating": 1236, "rd": 25, "wins": 80,
                              "losses": 85, "draws": 107, "sets": 272,
                              "version": "v51", "name": "Public ladder"}},
       "ladders": [{"ladder": "payday-cup-dec-2026", "rating": 1180,
                    "rd": 147, "games": 148}]}
LADDERS = {"ladders": [{"slug": "public", "status": "open"},
                       {"slug": "old-cup", "status": "closed"}]}


def stub(path):
    return {"/api/ladder": LADDER, "/api/ladders": LADDERS}.get(path, BOT)


class ArenaToolsTest(unittest.TestCase):
    def test_ladder_top_sorts_and_limits(self):
        top = arena_tools.ladder_top(limit=2, fetcher=stub)
        self.assertEqual([e["bot"] for e in top], ["alpha", "bravo"])

    def test_ladder_top_rejects_bad_limit(self):
        with self.assertRaises(ValueError):
            arena_tools.ladder_top(limit=0, fetcher=stub)

    def test_bot_name_validation(self):
        for bad in ("", "a b", "a/b"):
            with self.assertRaises(ValueError):
                arena_tools.bot_record(bad, fetcher=stub)

    def test_open_ladders_filters_closed(self):
        self.assertEqual([l["slug"] for l in arena_tools.open_ladders(stub)],
                         ["public"])

    def test_scout_report_surfaces_uncertainty_penalty(self):
        report = arena_tools.scout_report("racun-hemat", fetcher=stub)
        self.assertIn("rank 341 of 500", report)
        self.assertIn("50 points below rating", report)
        self.assertIn("80W-85L-107D", report)

    def test_compare_bots_rows(self):
        table = arena_tools.compare_bots("racun-hemat", "alpha", fetcher=stub)
        self.assertIn("racun-hemat", table)
        self.assertIn("score", table)


@unittest.skipUnless(os.environ.get("LIVE"), "set LIVE=1 for the live smoke test")
class LiveSmokeTest(unittest.TestCase):
    def test_live_public_reads(self):
        self.assertTrue(arena_tools.ladder_top(limit=3))
        self.assertIn("racun-hemat", arena_tools.scout_report("racun-hemat"))
        self.assertTrue(arena_tools.open_ladders())


if __name__ == "__main__":
    unittest.main()
