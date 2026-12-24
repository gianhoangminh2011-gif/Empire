"""Verification suite covering EAL-FOUNDATION-001 acceptance criteria AC-01..AC-10."""

import unittest

from eal import (
    BuildBuildingCommand,
    CommandError,
    EndTurnCommand,
    RandomStreams,
    ResourceStock,
    SetTaxRateCommand,
    apply_command,
    create_initial_state,
    resolve_turn,
    simulate,
    validate_state,
)
from eal.cli import main as cli_main


class TestEalFoundation001(unittest.TestCase):
    def test_ac01_ac02_initial_state_and_entities_valid(self) -> None:
        state = create_initial_state(seed=12345)
        validate_state(state)
        self.assertEqual(state.turn, 0)
        self.assertEqual(len(state.empires), 3)
        self.assertEqual(len(state.settlements), 3)

    def test_ac03_resources_obey_invariants(self) -> None:
        with self.assertRaises(ValueError):
            ResourceStock(food=-1)
        res = ResourceStock(food=5)
        after, shortages = res.apply_net(ResourceStock(food=2), ResourceStock(food=10))
        self.assertEqual(after.food, 0)
        self.assertEqual(shortages, ("food",))

    def test_ac04_seeded_random_streams_are_isolated_and_reproducible(self) -> None:
        rs1 = RandomStreams(99)
        rs2 = RandomStreams(99)
        self.assertEqual(rs1.stream("world", 0).randint(0, 1000), rs2.stream("world", 0).randint(0, 1000))
        self.assertNotEqual(rs1.stream("world", 0).random(), rs1.stream("ai", 0).random())

    def test_ac05_ac08_invalid_commands_raise_without_mutating_state(self) -> None:
        state = create_initial_state(seed=12345)
        snapshot = state
        with self.assertRaises(CommandError):
            apply_command(state, BuildBuildingCommand("auralis", "s_varkhan_1", "farm"))
        with self.assertRaises(CommandError):
            apply_command(state, SetTaxRateCommand("auralis", 95))
        self.assertEqual(state, snapshot)

    def test_ac06_ac07_deterministic_turn_resolution(self) -> None:
        cmds = (
            BuildBuildingCommand("auralis", "s_auralis_1", "academy"),
            SetTaxRateCommand("auralis", 18),
            EndTurnCommand(),
        )
        s_a = simulate(create_initial_state(seed=12345), cmds, turns=25)
        s_b = simulate(create_initial_state(seed=12345), cmds, turns=25)
        self.assertEqual(s_a, s_b)
        self.assertEqual(s_a.turn, 26)
        auralis = s_a.empires[0]
        self.assertGreater(auralis.resources.knowledge, 10)

    def test_ac10_100_turn_cli_scenario_completes(self) -> None:
        rc = cli_main(["simulate", "--turns", "100", "--seed", "12345"])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
