"""Unit tests for v0.2 world systems: geography, economy, crises, and intrigue."""

import random
import unittest

from empire.world.crises import (
    AssimilationState,
    RegionHealth,
    tick_assimilation,
    tick_famine_and_plague,
)
from empire.world.economy import FiscalState, tick_fiscal
from empire.world.geography import TERRAINS, SeaRoute, total_maritime_income
from empire.world.intrigue import (
    AllianceTreaty,
    AssassinationPlot,
    PowerState,
    resolve_assassination,
    tick_power_dynamics,
    tick_treaty,
)


class TestV02Systems(unittest.TestCase):
    def test_geography_chokepoint_and_blockade(self) -> None:
        self.assertTrue(TERRAINS["mountain_pass"].chokepoint)
        open_route = SeaRoute("r1", "port_a", "port_b", base_trade_value=15.0)
        blocked_route = SeaRoute("r2", "port_b", "port_c", base_trade_value=20.0, blockaded=True)
        self.assertEqual(total_maritime_income((open_route, blocked_route), merchant_count=2), 60.0)

    def test_fiscal_debasement_and_debt(self) -> None:
        fiscal = FiscalState(gold=10.0, tax_rate=0.30)
        updated, unrest, note = tick_fiscal(
            fiscal,
            taxable_population=10,
            trade_income=0.0,
            military_upkeep_gold=30.0,
            debase_coin=True,
        )
        self.assertGreater(updated.inflation, 1.0)
        self.assertLess(updated.coin_purity, 1.0)
        self.assertGreater(unrest, 0.0)
        self.assertIsNotNone(note)
        self.assertGreater(updated.effective_cost(100), 100)

    def test_rebellion_escalation_on_supply_cut(self) -> None:
        state = AssimilationState(
            doctrine_id="doc_castle",
            origin_faction="ironhold",
            remaining_days=10,
            unrest=98.0,
            supply_ok=False,
        )
        new_state, event = tick_assimilation(state, overextension_count=2)
        self.assertEqual(new_state.status, "rebellion")
        self.assertIsNotNone(event)

    def test_famine_triggers_plague_risk(self) -> None:
        region = RegionHealth("north", population=150, carrying_capacity=100, starvation_days=7)
        updated, unrest, events = tick_famine_and_plague(
            region, food_available=False, trade_from_infected=True, rng_roll=0.01
        )
        self.assertGreater(updated.plague_days_left, 0)
        self.assertGreater(unrest, 0.0)
        self.assertGreaterEqual(len(events), 2)

    def test_power_ambition_triggers_coup(self) -> None:
        power = PowerState("gov1", ambition=88.0, loyalty=20.0, provinces_held=4, subordinates=10)
        updated, msg = tick_power_dynamics(power, won_major_battle=True, stripped_power=True)
        self.assertEqual(updated.status, "coup")
        self.assertIsNotNone(msg)

    def test_assassination_is_deterministic_and_deathsworn_lowers_exposure(self) -> None:
        base_plot = AssassinationPlot(
            plot_id="p1",
            plotter_faction="player",
            target_bot_id="gov1",
            remaining_days=0,
            agent_skill=0.6,
            gold_spent=200,
            target_security=0.5,
            target_local_unrest=40.0,
        )
        res_a = resolve_assassination(base_plot, random.Random(123))
        res_b = resolve_assassination(base_plot, random.Random(123))
        self.assertEqual(res_a, res_b)

        zealot_plot = AssassinationPlot(
            plot_id="p2",
            plotter_faction="player",
            target_bot_id="gov1",
            remaining_days=0,
            agent_skill=0.6,
            gold_spent=200,
            target_security=0.5,
            target_local_unrest=40.0,
            use_deathsworn=True,
        )
        res_z = resolve_assassination(zealot_plot, random.Random(123))
        self.assertLess(res_z.exposure_chance, res_a.exposure_chance)
        self.assertGreater(res_z.success_chance, res_a.success_chance)

    def test_treaty_breaks_on_exposed_plot(self) -> None:
        treaty = AllianceTreaty("t1", "defensive", frozenset({"player", "ally"}), trust=40.0)
        broken, msg = tick_treaty(treaty, current_day=10, exposed_plot=True)
        self.assertFalse(broken.active)
        self.assertIsNotNone(msg)


if __name__ == "__main__":
    unittest.main()
