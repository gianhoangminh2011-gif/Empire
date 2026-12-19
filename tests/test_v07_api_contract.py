"""Tests for the JSON API contract bridging WorldEngine to external graphics clients."""

import unittest

from empire.server import EmpireSession, state_to_dict


class TestV07ApiContract(unittest.TestCase):
    def test_session_spawn_and_directive_flow(self) -> None:
        session = EmpireSession(seed=2027)
        snap0 = state_to_dict(session.state)
        self.assertEqual(snap0["tick"], 0)
        self.assertEqual(snap0["alive_count"], 0)

        res = session.advance([
            {"type": "spawn", "bot_id": "g1", "role": "gatherer"},
            {
                "type": "add_directive",
                "directive_id": "keep_food",
                "kind": "maintain_food_floor",
                "target_key": "food",
                "target_amount": 100,
                "tier": "CRITICAL",
                "order": 1,
            },
        ])
        self.assertEqual(res["state"]["tick"], 1)
        self.assertEqual(res["state"]["alive_count"], 1)
        self.assertTrue(any(e["kind"] == "spawned" for e in res["events"]))

    def test_invalid_command_raises_value_error(self) -> None:
        session = EmpireSession()
        with self.assertRaises(ValueError):
            session.advance([{"type": "nuke_everything"}])


if __name__ == "__main__":
    unittest.main()
