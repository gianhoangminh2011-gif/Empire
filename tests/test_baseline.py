"""Baseline unit tests covering immutability, gatekeepers, governor hierarchy, and determinism."""

import unittest
from dataclasses import FrozenInstanceError

from empire.agents.governor import Directive, DirectiveTier, OrderedDirective
from empire.agents.roster import BotRoster, spawn_bot
from empire.core.resources import INITIAL_RESOURCES, Resources
from empire.core.stats import BASE_ROLE_STATS, UpgradeRule, request_stat_upgrade
from empire.world.engine import (
    AddDirectiveCommand,
    SpawnCommand,
    UpgradeStatCommand,
    WorldState,
    simulate,
    step,
)
from empire.world.eras import TechSpec, validate_tech_spec


class TestEmpireBaseline(unittest.TestCase):
    def test_stats_and_resources_are_immutable(self) -> None:
        stats = BASE_ROLE_STATS["gatherer"]
        with self.assertRaises(FrozenInstanceError):
            stats.attack = 999  # type: ignore[misc]
        with self.assertRaises(FrozenInstanceError):
            INITIAL_RESOURCES.food = 0  # type: ignore[misc]

    def test_spawn_blocks_soft_lock_without_gatherer(self) -> None:
        roster = BotRoster(max_population=10)
        inv, new_roster, ev, err = spawn_bot(
            bot_id="s1",
            role="soldier",
            current_tick=0,
            inventory=INITIAL_RESOURCES,
            roster=roster,
        )
        self.assertIsNone(ev)
        self.assertIsNotNone(err)
        self.assertEqual(inv, INITIAL_RESOURCES)
        self.assertEqual(new_roster.count, 0)

    def test_spawn_deducts_resources_atomically(self) -> None:
        roster = BotRoster(max_population=10)
        inv, new_roster, ev, err = spawn_bot(
            bot_id="g1",
            role="gatherer",
            current_tick=0,
            inventory=INITIAL_RESOURCES,
            roster=roster,
        )
        self.assertIsNone(err)
        self.assertIsNotNone(ev)
        self.assertEqual(new_roster.alive_count, 1)
        self.assertEqual(inv.food, INITIAL_RESOURCES.food - 25)
        self.assertEqual(inv.wood, INITIAL_RESOURCES.wood - 10)

    def test_strict_stat_upgrade_gatekeeper(self) -> None:
        stats = BASE_ROLE_STATS["gatherer"]
        rule = UpgradeRule(
            stat="carry_capacity",
            step=10,
            hard_cap=40,
            min_completed_tasks=3,
            min_survival_ticks=5,
            gold_cost=20,
            cooldown_ticks=10,
        )
        # Fails when below milestones
        new_stats, ev, err = request_stat_upgrade(
            bot_id="g1",
            stats=stats,
            completed_tasks=1,
            survival_ticks=2,
            last_upgrade_tick=-100,
            rule=rule,
            current_tick=10,
            empire_gold=50,
        )
        self.assertIsNone(new_stats)
        self.assertIsNone(ev)
        self.assertIsNotNone(err)

        # Passes when all gates satisfied; old stats stay unchanged
        new_stats, ev, err = request_stat_upgrade(
            bot_id="g1",
            stats=stats,
            completed_tasks=3,
            survival_ticks=5,
            last_upgrade_tick=-100,
            rule=rule,
            current_tick=10,
            empire_gold=50,
        )
        self.assertIsNone(err)
        self.assertIsNotNone(new_stats)
        self.assertEqual(stats.carry_capacity, 20)
        self.assertEqual(new_stats.carry_capacity, 30)  # type: ignore[union-attr]

    def test_wmd_and_modern_tech_are_banned(self) -> None:
        with self.assertRaises(ValueError):
            validate_tech_spec(TechSpec("nuke", "early_modern", frozenset({"nuclear"})))
        with self.assertRaises(ValueError):
            validate_tech_spec(TechSpec("carrier", "early_modern", frozenset({"aircraft_carrier"})))
        with self.assertRaises(ValueError):
            validate_tech_spec(TechSpec("jet", "modern", frozenset()))
        # Allowed early-modern artillery passes
        validate_tech_spec(TechSpec("cannon", "early_modern", frozenset({"artillery"})))

    def test_engine_determinism_and_governor_hierarchy(self) -> None:
        schedule = {
            0: (
                SpawnCommand(bot_id="g1", role="gatherer"),
                SpawnCommand(bot_id="gov1", role="governor"),
                AddDirectiveCommand(
                    OrderedDirective(
                        directive=Directive("d_food", "gov1", "stockpile_resource", "food", 140, 5),
                        tier=DirectiveTier.CRITICAL,
                        order=1,
                    )
                ),
                AddDirectiveCommand(
                    OrderedDirective(
                        directive=Directive("d_wood", "gov1", "stockpile_resource", "wood", 100, 3),
                        tier=DirectiveTier.HIGH,
                        order=1,
                        depends_on=("d_food",),
                    )
                ),
            ),
        }
        state_a, events_a = simulate(WorldState.new_game(seed=7), days=25, schedule=schedule)
        state_b, events_b = simulate(WorldState.new_game(seed=7), days=25, schedule=schedule)
        self.assertEqual(state_a, state_b)
        self.assertEqual(events_a, events_b)
        self.assertIn("d_food", state_a.completed_directives)
        self.assertIn("d_wood", state_a.completed_directives)

    def test_upgrade_command_through_engine(self) -> None:
        state = WorldState.new_game(seed=1)
        state, _ = step(state, (SpawnCommand("g1", "gatherer"),))
        rule = UpgradeRule("carry_capacity", 10, 40, 0, 1, 10, 1)
        state2, events = step(state, (UpgradeStatCommand("g1", rule),))
        bot = state2.roster.get("g1")
        self.assertIsNotNone(bot)
        self.assertEqual(bot.stats.carry_capacity, 30)  # type: ignore[union-attr]
        self.assertTrue(any(e.kind == "stat_upgraded" for e in events))


if __name__ == "__main__":
    unittest.main()
