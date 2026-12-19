"""Unit tests for v0.6 frontier tribes, captives (POWs), and treason mechanics."""

import random
import unittest

from empire.world.tribes import (
    CaptivePool,
    FrontierTribe,
    TreasonCheck,
    evaluate_treason,
    handle_captives,
    raid_frontier_tribe,
    tick_frontier_tribe,
)


class TestV06TribesCaptivesTreason(unittest.TestCase):
    def test_tribe_raid_and_periodic_attack(self) -> None:
        tribe = FrontierTribe("t_forest", "Bộ lạc rừng sâu", strength=28, raid_interval_days=10)
        _, unrest_raid, food_lost, note = tick_frontier_tribe(tribe, day=10)
        self.assertGreater(food_lost, 0)
        self.assertGreater(unrest_raid, tribe.dread_unrest_per_day)
        self.assertIsNotNone(note)

        defeated, captives, loot, _ = raid_frontier_tribe(tribe, attacker_soldiers=4)
        self.assertFalse(defeated.active)
        self.assertEqual(loot, 60)
        self.assertGreater(captives, 0)

    def test_captive_actions(self) -> None:
        pool = CaptivePool(count=3, ransom_gold_each=35)

        pool1, gold, unrest, trust, risk, _ = handle_captives(pool, "ransom", 1)
        self.assertEqual(pool1.count, 2)
        self.assertEqual(gold, 35)
        self.assertEqual(risk, 0.0)

        pool2, _, unrest_a, _, risk_a, _ = handle_captives(pool1, "assimilate", 1)
        self.assertEqual(pool2.count, 1)
        self.assertGreater(unrest_a, 0.0)
        self.assertGreater(risk_a, 0.0)

        pool3, _, unrest_r, trust_r, _, _ = handle_captives(pool2, "release", 1)
        self.assertEqual(pool3.count, 0)
        self.assertLess(unrest_r, 0.0)
        self.assertGreater(trust_r, 0)

    def test_treason_is_deterministic_and_high_risk_triggers(self) -> None:
        low_check = TreasonCheck(governor_ambition=20, governor_loyalty=85, assimilated_captives=0)
        self.assertEqual(low_check.risk_percent, 0.0)
        self.assertEqual(evaluate_treason(low_check, random.Random(1))[0], "none")

        high_check = TreasonCheck(governor_ambition=95, governor_loyalty=15, assimilated_captives=2)
        self.assertGreaterEqual(high_check.risk_percent, 60.0)
        res_a = evaluate_treason(high_check, random.Random(7))
        res_b = evaluate_treason(high_check, random.Random(7))
        self.assertEqual(res_a, res_b)
        self.assertEqual(res_a[0], "defection")


if __name__ == "__main__":
    unittest.main()
