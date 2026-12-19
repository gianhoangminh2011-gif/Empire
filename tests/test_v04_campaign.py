"""End-to-end determinism and integration tests for v0.4 campaign."""

import unittest

from empire.scenario import run_integrated_campaign


class TestV04Campaign(unittest.TestCase):
    def test_integrated_campaign_is_deterministic(self) -> None:
        summary_a = run_integrated_campaign(days=180, seed=2027)
        summary_b = run_integrated_campaign(days=180, seed=2027)
        self.assertEqual(summary_a, summary_b)
        self.assertTrue(summary_a.taming_completed)
        self.assertEqual(summary_a.skill_version, 2)
        self.assertEqual(summary_a.assimilation.remaining_days, 0)
        self.assertIn("d_food", summary_a.completed_directives)


if __name__ == "__main__":
    unittest.main()
