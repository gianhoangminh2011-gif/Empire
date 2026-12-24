"""Unit tests for Commit B: dynamic bot spawning layer reusing BotRecord/BotRoster."""

from __future__ import annotations

import unittest
from dataclasses import replace

from empire.agents.roster import BotRecord, BotRoster
from empire.bots import (
    BOT_SPAWN_STREAM,
    BotActivityState,
    BotRegistry,
    SpawnRule,
    SpawnTriggerEvent,
    activity_state,
    evaluate_spawn_events,
    mark_dead,
    next_bot_id,
)
from empire.core.stats import BASE_ROLE_STATS
from empire.world.engine import WorldState


class TestDynamicBots(unittest.TestCase):
    def _sample_state(self, *, seed: int = 101) -> WorldState:
        return WorldState.new_game(seed=seed, max_population=10)

    def test_world_state_defaults_and_id_sequence_persistence(self) -> None:
        state0 = self._sample_state()
        self.assertEqual(state0.stream_cursors, ())
        self.assertEqual(state0.next_bot_seq, 0)

        id1, state1 = next_bot_id(state0)
        id2, state2 = next_bot_id(state1)
        self.assertEqual(id1, "bot_0_000000")
        self.assertEqual(id2, "bot_0_000001")
        self.assertEqual(state0.next_bot_seq, 0)
        self.assertEqual(state2.next_bot_seq, 2)

        # Simulate save/load restoring next_bot_seq and stream_cursors at tick 5.
        reloaded = replace(state2, tick=5)
        id3, state3 = next_bot_id(reloaded)
        self.assertEqual(id3, "bot_5_000002")
        self.assertEqual(state3.next_bot_seq, 3)

    def test_registry_and_lifecycle_reuse_bot_record_and_skip_dead(self) -> None:
        stats = BASE_ROLE_STATS["gatherer"]
        b_active = BotRecord(bot_id="bot_0_000000", role="gatherer", stats=stats, current_task_id="t1")
        b_idle = BotRecord(bot_id="bot_0_000001", role="gatherer", stats=stats)
        b_dead = BotRecord(bot_id="bot_0_000002", role="gatherer", stats=stats, alive=False)

        roster = BotRoster(max_population=10).add(b_idle).add(b_active).add(b_dead)
        self.assertIs(activity_state(b_active), BotActivityState.ACTIVE)
        self.assertIs(activity_state(b_idle), BotActivityState.IDLE)
        self.assertIs(activity_state(b_dead), BotActivityState.DEAD)

        reg = BotRegistry(roster)
        seen: list[str] = []
        processed = reg.tick_active(tick=3, handler=lambda bot, _t: seen.append(bot.bot_id))
        self.assertEqual(processed, 1)
        self.assertEqual(seen, ["bot_0_000000"])

        # mark_dead returns a new roster without mutating the old one.
        updated_roster = mark_dead(roster, "bot_0_000000")
        self.assertTrue(roster.get("bot_0_000000").alive)  # type: ignore[union-attr]
        self.assertFalse(updated_roster.get("bot_0_000000").alive)  # type: ignore[union-attr]
        self.assertIsNone(updated_roster.get("bot_0_000000").current_task_id)  # type: ignore[union-attr]

    def test_spawn_director_deterministic_order_and_isolated_stream(self) -> None:
        state = replace(
            self._sample_state(seed=777),
            stream_cursors=(("world.crisis", 4), ("world.treason", 2)),
        )
        rules = (
            SpawnRule(event_type="settlement_founded", role="gatherer", chance=0.8),
            SpawnRule(event_type="trade_port_built", role="merchant", chance=1.0),
        )
        ev_a = SpawnTriggerEvent(tick=1, event_type="settlement_founded", region_id="r1")
        ev_b = SpawnTriggerEvent(tick=1, event_type="trade_port_built", region_id="r2")

        decisions_1, state_1 = evaluate_spawn_events(state, (ev_a, ev_b), rules)
        decisions_2, state_2 = evaluate_spawn_events(state, (ev_b, ev_a), rules)

        self.assertEqual(decisions_1, decisions_2)
        self.assertEqual(state_1.stream_cursors, state_2.stream_cursors)
        self.assertEqual(state_1.next_bot_seq, state_2.next_bot_seq)

        cursor_map = dict(state_1.stream_cursors)
        self.assertEqual(cursor_map["world.crisis"], 4)
        self.assertEqual(cursor_map["world.treason"], 2)
        self.assertGreater(cursor_map[BOT_SPAWN_STREAM], 0)

    def test_spawn_director_respects_max_alive_for_role(self) -> None:
        stats = BASE_ROLE_STATS["gatherer"]
        existing = BotRecord(bot_id="g1", role="gatherer", stats=stats)
        roster = BotRoster(max_population=10).add(existing)
        state = replace(self._sample_state(seed=12), roster=roster)

        rules = (SpawnRule(event_type="harvest_boom", role="gatherer", chance=1.0, max_alive_for_role=1),)
        events = (SpawnTriggerEvent(tick=2, event_type="harvest_boom", region_id="r1"),)
        decisions, next_state = evaluate_spawn_events(state, events, rules)

        self.assertEqual(decisions, ())
        self.assertEqual(next_state.next_bot_seq, 0)


if __name__ == "__main__":
    unittest.main()
