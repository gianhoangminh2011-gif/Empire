"""Command-line interface for running deterministic EAL-FOUNDATION-001 scenarios."""

from __future__ import annotations

import argparse

from eal.commands import BuildBuildingCommand
from eal.engine import create_initial_state, simulate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="eal.cli", description="EMPIRE: AGE OF LEGACY simulation CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sim_p = sub.add_parser("simulate", help="Run a deterministic campaign simulation")
    sim_p.add_argument("--turns", type=int, default=100)
    sim_p.add_argument("--seed", type=int, default=12345)

    args = parser.parse_args(argv)
    if args.command == "simulate":
        state = create_initial_state(seed=args.seed)
        state = simulate(
            state,
            commands=(BuildBuildingCommand("auralis", "s_auralis_1", "academy"),),
            turns=args.turns,
        )
        print(f"EAL Simulation completed: turn={state.turn}, seed={state.seed}, events={len(state.history)}")
        for e in state.empires:
            print(
                f"  {e.name:8s} | food={e.resources.food:4d} wood={e.resources.wood:4d} "
                f"stone={e.resources.stone:4d} iron={e.resources.iron:4d} "
                f"gold={e.resources.gold:4d} know={e.resources.knowledge:4d}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
