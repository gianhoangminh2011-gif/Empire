"""Unit tests for immutable counter-based BLAKE2b RandomStreams (Commit A)."""

from __future__ import annotations

import json
import unittest

from empire.core.random_streams import RandomStreams


class TestRandomStreams(unittest.TestCase):
    def test_invariants_sort_and_reject_invalid_cursors(self) -> None:
        rs = RandomStreams(seed=42, stream_cursors=(("world.treason", 3), ("world.bot_spawn", 1)))
        self.assertEqual(rs.stream_cursors, (("world.bot_spawn", 1), ("world.treason", 3)))

        with self.assertRaises(ValueError):
            RandomStreams(seed=42, stream_cursors=(("a", 1), ("a", 2)))
        with self.assertRaises(ValueError):
            RandomStreams(seed=42, stream_cursors=(("a", -1),))
        with self.assertRaises(ValueError):
            RandomStreams(seed=42, stream_cursors=(("", 0),))
        with self.assertRaises(TypeError):
            RandomStreams(seed=42, stream_cursors=(("a", True),))  # type: ignore[arg-type]

    def test_immutability_and_continuous_cursor_progression(self) -> None:
        rs0 = RandomStreams(seed="campaign-001")
        v1, rs1 = rs0.next_u64("world.bot_spawn")
        v2, rs2 = rs1.next_u64("world.bot_spawn")

        self.assertEqual(rs0.cursor("world.bot_spawn"), 0)
        self.assertEqual(rs1.cursor("world.bot_spawn"), 1)
        self.assertEqual(rs2.cursor("world.bot_spawn"), 2)
        self.assertNotEqual(v1, v2)

        # Drawing again from rs0 replays the exact first draw.
        v1_replay, _ = rs0.next_u64("world.bot_spawn")
        self.assertEqual(v1, v1_replay)

    def test_stream_isolation(self) -> None:
        rs = RandomStreams(seed=999)
        bot_a, rs_after_bot = rs.next_u64("world.bot_spawn")
        crisis_1, _ = rs_after_bot.next_u64("world.crisis")

        # Drawing crisis directly from original state yields the same crisis value.
        crisis_direct, _ = rs.next_u64("world.crisis")
        self.assertEqual(crisis_1, crisis_direct)
        self.assertNotEqual(bot_a, crisis_direct)

    def test_seed_type_is_encoded_distinctly(self) -> None:
        v_int, _ = RandomStreams(seed=42).next_u64("world.bot_spawn")
        v_str, _ = RandomStreams(seed="42").next_u64("world.bot_spawn")
        self.assertNotEqual(v_int, v_str)

    def test_length_prefixed_framing_avoids_delimiter_collision(self) -> None:
        v_a, _ = RandomStreams(seed="a:1", stream_cursors=(("b", 2),)).next_u64("b")
        v_b, _ = RandomStreams(seed="a", stream_cursors=(("1:b", 2),)).next_u64("1:b")
        self.assertNotEqual(v_a, v_b)

    def test_save_load_json_roundtrip_and_unsorted_input(self) -> None:
        rs = RandomStreams(seed=12345)
        for _ in range(5):
            _, rs = rs.next_u64("world.bot_spawn")
        for _ in range(3):
            _, rs = rs.next_u64("world.crisis")

        expected_next, _ = rs.next_u64("world.bot_spawn")
        payload = json.dumps(rs.to_dict())
        loaded = RandomStreams.from_dict(json.loads(payload))
        self.assertEqual(loaded, rs)
        actual_next, _ = loaded.next_u64("world.bot_spawn")
        self.assertEqual(actual_next, expected_next)

        # Unsorted JSON list is normalized to canonical sorted tuple.
        unsorted = {
            "seed": 12345,
            "stream_cursors": [["world.treason", 4], ["world.bot_spawn", 2]],
        }
        normalized = RandomStreams.from_dict(unsorted)
        self.assertEqual(
            normalized.stream_cursors,
            (("world.bot_spawn", 2), ("world.treason", 4)),
        )

    def test_unbiased_int_range_float_and_choice_bounds(self) -> None:
        rs = RandomStreams(seed="bounds-test")
        for _ in range(50):
            n, rs = rs.next_int("world.events", 7)
            self.assertGreaterEqual(n, 0)
            self.assertLess(n, 7)

            r, rs = rs.next_range("world.events", -3, 5)
            self.assertGreaterEqual(r, -3)
            self.assertLessEqual(r, 5)

            f, rs = rs.next_float("world.events")
            self.assertGreaterEqual(f, 0.0)
            self.assertLess(f, 1.0)

            picked, rs = rs.choice("world.events", ("farm", "mine", "port"))
            self.assertIn(picked, ("farm", "mine", "port"))

        with self.assertRaises(ValueError):
            rs.next_int("world.events", 0)
        with self.assertRaises(ValueError):
            rs.next_range("world.events", 5, 2)
        with self.assertRaises(ValueError):
            rs.choice("world.events", ())


if __name__ == "__main__":
    unittest.main()
