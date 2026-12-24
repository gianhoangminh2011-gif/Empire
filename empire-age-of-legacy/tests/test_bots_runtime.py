"""Unit tests for deterministic Bot Core + World NPC runtime."""

import time
import unittest

from eal.bots.core.bot import BotStatus, BotTier
from eal.bots.core.bot_factory import BotFactory
from eal.bots.core.bot_id_generator import BotIdGenerator
from eal.bots.core.bot_lifecycle import InvalidTransitionError
from eal.bots.core.bot_registry import BotRegistry, DuplicateBotIdError
from eal.bots.npc.npc_director import NpcDirector, NpcSpawner, WorldEvent
from eal.bots.npc.npc_types import NpcType
from eal.bots.runtime.activity_scheduler import ActivityScheduler


class TestDynamicBotSystem(unittest.TestCase):
    def _run_scenario(self) -> tuple[BotRegistry, BotIdGenerator]:
        id_gen = BotIdGenerator()
        reg = BotRegistry()
        director = NpcDirector(NpcSpawner(BotFactory(id_gen), reg), reg)
        events = (
            WorldEvent(turn=3, event_type="war_declared", owner_id="auralis", location_id="s_auralis_1"),
            WorldEvent(turn=1, event_type="construction:market", owner_id="elyndor", location_id="s_elyndor_1"),
            WorldEvent(turn=2, event_type="settlement_growth", owner_id="auralis", location_id="s_auralis_1"),
        )
        director.handle_events(events)
        return reg, id_gen

    def test_deterministic_spawn_and_unique_ids(self) -> None:
        reg_a, _ = self._run_scenario()
        reg_b, _ = self._run_scenario()
        ids_a = [b.bot_id for b in reg_a.all_bots()]
        ids_b = [b.bot_id for b in reg_b.all_bots()]
        self.assertEqual(ids_a, ids_b)
        self.assertEqual(len(ids_a), len(set(ids_a)))
        self.assertEqual(len(ids_a), 6)  # 2 merchants + 1 citizen + 3 guards

    def test_save_and_restore_preserves_id_sequence(self) -> None:
        reg, id_gen = self._run_scenario()
        snap = reg.snapshot(id_gen)
        restored_reg, restored_gen = BotRegistry.from_snapshot(snap)
        self.assertEqual(restored_gen.sequence, id_gen.sequence)

        new_bot = BotFactory(restored_gen).create(
            tier=BotTier.NPC,
            bot_type=NpcType.COURIER.value,
            owner_id="auralis",
            location_id="s_auralis_1",
            turn=4,
        )
        self.assertNotIn(new_bot.bot_id, {b.bot_id for b in restored_reg.all_bots()})
        restored_reg.register(new_bot)
        with self.assertRaises(DuplicateBotIdError):
            restored_reg.register(new_bot)

    def test_lifecycle_and_inactive_bots_are_skipped(self) -> None:
        reg, _ = self._run_scenario()
        bots = reg.all_bots()
        reg.set_status(bots[0].bot_id, BotStatus.IDLE, turn=5)
        reg.set_status(bots[1].bot_id, BotStatus.DESPAWNED, turn=5)
        with self.assertRaises(InvalidTransitionError):
            reg.set_status(bots[1].bot_id, BotStatus.ACTIVE, turn=6)

        visited: list[str] = []
        count = ActivityScheduler(reg).tick_active(turn=6, handler=lambda b, _: visited.append(b.bot_id))
        self.assertEqual(count, 4)
        self.assertNotIn(bots[0].bot_id, visited)
        self.assertNotIn(bots[1].bot_id, visited)

    def test_benchmark_1000_npcs_tick(self) -> None:
        id_gen = BotIdGenerator()
        reg = BotRegistry()
        spawner = NpcSpawner(BotFactory(id_gen), reg)
        t0 = time.perf_counter()
        for i in range(1000):
            status = BotStatus.ACTIVE if i % 4 == 0 else BotStatus.IDLE
            spawner.spawn_npc(npc_type=NpcType.CITIZEN, owner_id="auralis", location_id="s_auralis_1", turn=1, status=status)
        spawn_ms = (time.perf_counter() - t0) * 1000
        t1 = time.perf_counter()
        active = ActivityScheduler(reg).tick_active(turn=2, handler=lambda b, _: None)
        tick_ms = (time.perf_counter() - t1) * 1000
        self.assertEqual(active, 250)
        self.assertLess(spawn_ms + tick_ms, 2000.0)


if __name__ == "__main__":
    unittest.main()
