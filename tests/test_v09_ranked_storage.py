"""Tests for SQLite ranked storage, Elo history, and leaderboard (v0.9)."""

import sqlite3
import unittest

from empire.ranked.storage import RankedStore


class TestRankedStorage(unittest.TestCase):
    def test_record_match_updates_elo_and_history(self) -> None:
        with RankedStore() as store:
            rec = store.record_match(
                "m_001",
                seed=42,
                starting_era="ancient",
                days_elapsed=95,
                player_a="alpha",
                player_b="beta",
                winner="alpha",
            )
            self.assertEqual(rec.player_a_elo, 1216.0)
            self.assertEqual(rec.player_b_elo, 1184.0)

            alpha = store.get_player("alpha")
            beta = store.get_player("beta")
            self.assertEqual((alpha.elo, alpha.wins, alpha.losses), (1216.0, 1, 0))
            self.assertEqual((beta.elo, beta.wins, beta.losses), (1184.0, 0, 1))

            hist = store.get_elo_history("alpha")
            self.assertEqual(len(hist), 1)
            self.assertEqual(hist[0].delta, 16.0)

    def test_draw_and_leaderboard_ordering(self) -> None:
        with RankedStore() as store:
            store.record_match(
                "m_1",
                seed=1,
                starting_era="medieval",
                days_elapsed=120,
                player_a="alpha",
                player_b="beta",
                winner="beta",
            )
            store.record_match(
                "m_2",
                seed=2,
                starting_era="early_modern",
                days_elapsed=60,
                player_a="alpha",
                player_b="beta",
                winner=None,
            )
            board = store.get_leaderboard()
            self.assertEqual([p.player_id for p in board], ["beta", "alpha"])
            self.assertEqual(board[0].draws, 1)
            self.assertEqual(board[1].draws, 1)
            self.assertEqual(len(store.get_recent_matches()), 2)

    def test_rejects_duplicate_match_and_self_play(self) -> None:
        with RankedStore() as store:
            with self.assertRaises(ValueError):
                store.record_match(
                    "m_self",
                    seed=7,
                    starting_era="ancient",
                    days_elapsed=10,
                    player_a="alpha",
                    player_b="alpha",
                    winner="alpha",
                )

            store.record_match(
                "m_dup",
                seed=7,
                starting_era="ancient",
                days_elapsed=10,
                player_a="alpha",
                player_b="beta",
                winner="alpha",
            )
            with self.assertRaises(sqlite3.IntegrityError):
                store.record_match(
                    "m_dup",
                    seed=8,
                    starting_era="ancient",
                    days_elapsed=12,
                    player_a="alpha",
                    player_b="beta",
                    winner="beta",
                )


if __name__ == "__main__":
    unittest.main()
