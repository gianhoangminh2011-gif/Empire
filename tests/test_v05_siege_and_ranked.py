"""Unit tests for v0.5 siege combat, ranked duel, and Governor anti-famine standing order."""

import unittest

from empire.agents.governor import Directive, DirectiveTier, OrderedDirective
from empire.core.resources import INITIAL_RESOURCES
from empire.ranked.match import RankedMatchConfig
from empire.ranked.siege import FortressState, SiegeArmy, resolve_siege_day, run_ranked_siege_duel
from empire.world.engine import AddDirectiveCommand, SpawnCommand, WorldState, simulate


class TestV05SiegeAndRanked(unittest.TestCase):
    def test_early_modern_artillery_breaks_walls_faster_than_medieval(self) -> None:
        atk = SiegeArmy("attacker", soldiers=60, artillery_power=12.0)
        dfn = FortressState("defender", wall_hp=100.0, max_wall_hp=100.0, garrison=40)

        med = resolve_siege_day(1, "medieval", atk, dfn)
        mod = resolve_siege_day(1, "early_modern", atk, dfn)
        self.assertLess(mod.defender.wall_hp, med.defender.wall_hp)

    def test_deathsworn_sabotage_is_countered_by_confidants(self) -> None:
        atk = SiegeArmy("attacker", soldiers=50, deathsworn_saboteurs=2)
        low_sec = FortressState("defender", wall_hp=100.0, max_wall_hp=100.0, garrison=30, confidants=0)
        high_sec = FortressState("defender", wall_hp=100.0, max_wall_hp=100.0, garrison=30, confidants=2)

        r_low = resolve_siege_day(1, "medieval", atk, low_sec)
        r_high = resolve_siege_day(1, "medieval", atk, high_sec)
        self.assertLess(r_low.defender.wall_hp, r_high.defender.wall_hp)
        self.assertEqual(r_low.attacker.deathsworn_saboteurs, 0)

    def test_ranked_siege_duel_updates_elo_deterministically(self) -> None:
        cfg = RankedMatchConfig("r_duel_1", seed=101, starting_resources=INITIAL_RESOURCES, max_days=60, starting_era="early_modern")
        atk = SiegeArmy("alpha", soldiers=80, artillery_power=15.0, deathsworn_saboteurs=1)
        dfn = FortressState("beta", wall_hp=80.0, max_wall_hp=80.0, garrison=45)

        res_a = run_ranked_siege_duel(cfg, atk, dfn)
        res_b = run_ranked_siege_duel(cfg, atk, dfn)
        self.assertEqual(res_a, res_b)
        self.assertEqual(res_a.winner, "alpha")
        self.assertGreater(res_a.new_ratings[0], 1200.0)
        self.assertLess(res_a.new_ratings[1], 1200.0)

    def test_governor_standing_order_prevents_famine_over_180_days(self) -> None:
        schedule = {
            0: (
                SpawnCommand("g1", "gatherer"),
                SpawnCommand("g2", "gatherer"),
                SpawnCommand("gov1", "governor"),
                AddDirectiveCommand(
                    OrderedDirective(
                        Directive("keep_food", "gov1", "maintain_food_floor", "food", 80, 5),
                        tier=DirectiveTier.CRITICAL,
                        order=1,
                    )
                ),
            )
        }
        state, events = simulate(WorldState.new_game(seed=5), days=180, schedule=schedule)
        self.assertGreater(state.resources.food, 0)
        self.assertFalse(any(e.kind == "famine_warning" for e in events))


if __name__ == "__main__":
    unittest.main()
