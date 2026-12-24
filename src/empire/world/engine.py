"""Headless, immutable, deterministic WorldEngine."""

from dataclasses import dataclass, replace
from typing import Literal

from empire.agents.governor import OrderedDirective, run_governor_queue
from empire.agents.roster import BotRoster, spawn_bot
from empire.core.random_streams import normalize_cursors
from empire.core.resources import INITIAL_RESOURCES, Resources
from empire.core.stats import UpgradeRule, request_stat_upgrade
from empire.world.eras import EraName, SeasonConfig
from empire.world.tasks import TaskBoard


@dataclass(frozen=True, slots=True)
class SpawnCommand:
    bot_id: str
    role: str


@dataclass(frozen=True, slots=True)
class AddDirectiveCommand:
    item: OrderedDirective


@dataclass(frozen=True, slots=True)
class UpgradeStatCommand:
    bot_id: str
    rule: UpgradeRule


Command = SpawnCommand | AddDirectiveCommand | UpgradeStatCommand


@dataclass(frozen=True, slots=True)
class WorldEvent:
    tick: int
    kind: Literal[
        "spawned",
        "spawn_rejected",
        "stat_upgraded",
        "stat_rejected",
        "directive_added",
        "directive_achieved",
        "task_created",
        "task_assigned",
        "task_completed",
        "famine_warning",
    ]
    message: str


@dataclass(frozen=True, slots=True)
class WorldState:
    tick: int
    era: EraName
    resources: Resources
    roster: BotRoster
    board: TaskBoard
    directives: tuple[OrderedDirective, ...] = ()
    completed_directives: frozenset[str] = frozenset()
    food_upkeep_per_bot: int = 1
    seed: int = 42
    season: SeasonConfig = SeasonConfig()
    stream_cursors: tuple[tuple[str, int], ...] = ()
    next_bot_seq: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "stream_cursors", normalize_cursors(self.stream_cursors))
        if isinstance(self.next_bot_seq, bool) or not isinstance(self.next_bot_seq, int) or self.next_bot_seq < 0:
            raise ValueError(f"next_bot_seq phải là số nguyên không âm, nhận {self.next_bot_seq!r}")

    @classmethod
    def new_game(
        cls,
        *,
        seed: int = 42,
        max_population: int = 20,
        starting_resources: Resources = INITIAL_RESOURCES,
    ) -> "WorldState":
        return cls(
            tick=0,
            era="ancient",
            resources=starting_resources,
            roster=BotRoster(max_population=max_population),
            board=TaskBoard(),
            seed=seed,
        )


def step(
    state: WorldState,
    commands: tuple[Command, ...] = (),
) -> tuple[WorldState, tuple[WorldEvent, ...]]:
    events: list[WorldEvent] = []
    resources = state.resources
    roster = state.roster
    board = state.board
    directives = state.directives
    completed_directives = state.completed_directives

    # 1. Apply player commands through strict gatekeepers
    for cmd in commands:
        if isinstance(cmd, SpawnCommand):
            resources, roster, spawn_ev, err = spawn_bot(
                bot_id=cmd.bot_id,
                role=cmd.role,
                current_tick=state.tick,
                inventory=resources,
                roster=roster,
            )
            if err is not None:
                events.append(WorldEvent(state.tick, "spawn_rejected", err))
            elif spawn_ev is not None:
                events.append(
                    WorldEvent(state.tick, "spawned", f"Spawn {spawn_ev.role} ({spawn_ev.bot_id}).")
                )

        elif isinstance(cmd, AddDirectiveCommand):
            directives = (*directives, cmd.item)
            events.append(
                WorldEvent(
                    state.tick,
                    "directive_added",
                    f"Thêm chỉ thị {cmd.item.directive.directive_id} (tier {cmd.item.tier.name}).",
                )
            )

        elif isinstance(cmd, UpgradeStatCommand):
            bot = roster.get(cmd.bot_id)
            if bot is None:
                events.append(
                    WorldEvent(state.tick, "stat_rejected", f"Không tìm thấy bot {cmd.bot_id}.")
                )
                continue
            new_stats, up_ev, err = request_stat_upgrade(
                bot_id=bot.bot_id,
                stats=bot.stats,
                completed_tasks=bot.completed_tasks,
                survival_ticks=bot.survival_ticks,
                last_upgrade_tick=bot.last_upgrade_tick,
                rule=cmd.rule,
                current_tick=state.tick,
                empire_gold=resources.gold,
            )
            if err is not None or new_stats is None or up_ev is None:
                events.append(WorldEvent(state.tick, "stat_rejected", err or "Từ chối nâng stat."))
            else:
                resources = resources.spend(Resources(gold=up_ev.gold_spent))
                roster = roster.update(
                    replace(bot, stats=new_stats, last_upgrade_tick=state.tick)
                )
                events.append(
                    WorldEvent(
                        state.tick,
                        "stat_upgraded",
                        f"{up_ev.bot_id}: {up_ev.stat} {up_ev.old_value} -> {up_ev.new_value}.",
                    )
                )

    # 2. Daily survival & logistics upkeep (1 tick = 1 day)
    roster = roster.tick_survival()
    food_needed = roster.alive_count * state.food_upkeep_per_bot
    if food_needed > 0:
        if resources.food >= food_needed:
            resources = resources.spend(Resources(food=food_needed))
        else:
            resources = replace(resources, food=0)
            events.append(
                WorldEvent(state.tick, "famine_warning", f"Thiếu lương thực (cần {food_needed}).")
            )

    # 3. Governor plans tasks in strict (tier, order) hierarchy
    plans = run_governor_queue(
        queue=directives,
        completed_ids=completed_directives,
        tick=state.tick,
        inventory=resources,
        roster=roster,
        board=board,
    )
    for plan in plans:
        if plan.status == "achieved":
            completed_directives = completed_directives | {plan.directive_id}
            events.append(
                WorldEvent(
                    state.tick,
                    "directive_achieved",
                    f"Hoàn thành chỉ thị {plan.directive_id}.",
                )
            )
        for task in plan.new_tasks:
            board = board.submit(task)
            events.append(
                WorldEvent(
                    state.tick,
                    "task_created",
                    f"Tạo task {task.task_id} ({task.required_role}: {task.kind}).",
                )
            )

    # 4. Assign ready tasks to idle bots of matching role
    for task in board.ready_tasks():
        candidates = roster.idle_by_role(task.required_role)
        if not candidates:
            continue
        chosen = sorted(candidates, key=lambda b: b.bot_id)[0]
        board, updated_bot = board.assign(task.task_id, chosen)
        roster = roster.update(updated_bot)
        events.append(
            WorldEvent(
                state.tick,
                "task_assigned",
                f"Giao {task.task_id} cho {chosen.bot_id}.",
            )
        )

    # 5. Advance assigned tasks by 1 day and deposit harvested resources
    for bot in sorted(roster.all_bots(), key=lambda b: b.bot_id):
        if not bot.alive or bot.current_task_id is None:
            continue
        task = board.get(bot.current_task_id)
        if task is None:
            continue
        board, updated_bot, done = board.advance_task(task.task_id, bot)
        roster = roster.update(updated_bot)
        if done:
            res_name = task.payload.get("resource")
            amount = task.payload.get("amount")
            if isinstance(res_name, str) and isinstance(amount, int) and amount > 0:
                if res_name in ("food", "wood", "stone", "gold"):
                    resources = resources.add(Resources(**{res_name: amount}))
            events.append(
                WorldEvent(
                    state.tick,
                    "task_completed",
                    f"{updated_bot.bot_id} hoàn thành {task.task_id}.",
                )
            )

    next_state = replace(
        state,
        tick=state.tick + 1,
        resources=resources,
        roster=roster,
        board=board,
        directives=directives,
        completed_directives=completed_directives,
    )
    return next_state, tuple(events)


def simulate(
    initial: WorldState,
    days: int,
    schedule: dict[int, tuple[Command, ...]] | None = None,
) -> tuple[WorldState, tuple[WorldEvent, ...]]:
    state = initial
    all_events: list[WorldEvent] = []
    cmd_schedule = schedule or {}

    for _ in range(days):
        cmds = cmd_schedule.get(state.tick, ())
        state, day_events = step(state, cmds)
        all_events.extend(day_events)

    return state, tuple(all_events)
