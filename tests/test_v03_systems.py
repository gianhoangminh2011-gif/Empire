"""Unit tests for v0.3 systems: doctrines, domestication, skill training, and ranked Elo."""

import random
import unittest

from empire.agents.training import SkillState, TrainingJob, finalize_training
from empire.core.resources import INITIAL_RESOURCES
from empire.ranked.match import RankedMatchConfig, update_elo
from empire.world.doctrines import Doctrine, DoctrineModifiers, compose_doctrines
from empire.world.domestication import (
    CompanionSpec,
    DeathswornTrainingJob,
    TamingJob,
    resolve_deathsworn_conditioning,
    tick_taming,
)


class TestV03Systems(unittest.TestCase):
    def test_compose_doctrines_and_slot_limit(self) -> None:
        d1 = Doctrine(
            "d_steppe", "steppe", "ancient", "Phục kích thảo nguyên",
            DoctrineModifiers(ambush_bonus=1.4), assimilate_days=15, slot_cost=1,
        )
        d2 = Doctrine(
            "d_foundry", "iron_city", "early_modern", "Xưởng đúc pháo",
            DoctrineModifiers(artillery_pierce=0.5), assimilate_days=30, slot_cost=2,
        )
        combined = compose_doctrines((d1, d2), max_slots=3)
        self.assertEqual(combined.ambush_bonus, 1.4)
        self.assertEqual(combined.artillery_pierce, 0.5)
        with self.assertRaises(ValueError):
            compose_doctrines((d1, d2), max_slots=2)

    def test_animal_taming_and_starvation(self) -> None:
        spec = CompanionSpec("messenger_bird", taming_days=2, food_upkeep_per_day=0.2, report_delay_cut=2)
        job = TamingJob("t1", spec, "s1", remaining_days=2)
        job, done, _ = tick_taming(job, food_supplied=True)
        self.assertFalse(done)
        job, done, _ = tick_taming(job, food_supplied=True)
        self.assertTrue(done)

    def test_deathsworn_conditioning_is_deterministic(self) -> None:
        job = DeathswornTrainingJob(
            "dz1", "b1", "player", remaining_days=0, origin_unrest=10.0, bond_score=90.0
        )
        _, out_a, alg_a, _ = resolve_deathsworn_conditioning(job, random.Random(42))
        _, out_b, alg_b, _ = resolve_deathsworn_conditioning(job, random.Random(42))
        self.assertEqual(out_a, out_b)
        self.assertEqual(alg_a, alg_b)

    def test_skill_training_eval_gate(self) -> None:
        current = SkillState("gathering", version=1, eval_score=0.60)
        job = TrainingJob("g1", "gathering", target_version=2, remaining_ticks=0, samples_used=20, required_samples=15, min_eval_score=0.75)

        failed_skill, ok, _ = finalize_training(job, current, eval_score=0.70)
        self.assertFalse(ok)
        self.assertEqual(failed_skill.version, 1)

        passed_skill, ok, _ = finalize_training(job, current, eval_score=0.82)
        self.assertTrue(ok)
        self.assertEqual(passed_skill.version, 2)

    def test_ranked_match_and_elo(self) -> None:
        cfg = RankedMatchConfig("m1", seed=99, starting_resources=INITIAL_RESOURCES, max_days=180)
        self.assertFalse(cfg.allow_diplomacy)
        new_w, new_l = update_elo(1200.0, 1200.0)
        self.assertGreater(new_w, 1200.0)
        self.assertLess(new_l, 1200.0)


if __name__ == "__main__":
    unittest.main()
