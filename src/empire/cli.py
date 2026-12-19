"""Minimal CLI demo running a 30-day headless Empire Bots baseline simulation."""

from empire.agents.governor import Directive, DirectiveTier, OrderedDirective
from empire.world.engine import AddDirectiveCommand, SpawnCommand, WorldState, simulate


def main() -> None:
    initial = WorldState.new_game(seed=42)
    schedule = {
        0: (
            SpawnCommand(bot_id="g1", role="gatherer"),
            SpawnCommand(bot_id="g2", role="gatherer"),
            SpawnCommand(bot_id="gov1", role="governor"),
            AddDirectiveCommand(
                OrderedDirective(
                    directive=Directive(
                        directive_id="d_food",
                        governor_id="gov1",
                        kind="stockpile_resource",
                        target_key="food",
                        target_amount=180,
                        priority=5,
                    ),
                    tier=DirectiveTier.CRITICAL,
                    order=1,
                )
            ),
            AddDirectiveCommand(
                OrderedDirective(
                    directive=Directive(
                        directive_id="d_wood",
                        governor_id="gov1",
                        kind="stockpile_resource",
                        target_key="wood",
                        target_amount=120,
                        priority=3,
                    ),
                    tier=DirectiveTier.HIGH,
                    order=1,
                    depends_on=("d_food",),
                )
            ),
        ),
    }

    final_state, events = simulate(initial, days=30, schedule=schedule)
    print(f"=== Kết thúc sau {final_state.tick} ngày game (era: {final_state.era}) ===")
    print(f"Kho tài nguyên: {final_state.resources}")
    print(f"Số bot sống: {final_state.roster.alive_count}/{final_state.roster.max_population}")
    print(f"Chỉ thị đã hoàn thành: {sorted(final_state.completed_directives)}")
    print(f"Tổng sự kiện ghi nhận: {len(events)}")
    for bot in final_state.roster.all_bots():
        print(
            f"  - {bot.bot_id} ({bot.role}): completed_tasks={bot.completed_tasks}, "
            f"survival_ticks={bot.survival_ticks}"
        )


if __name__ == "__main__":
    main()
