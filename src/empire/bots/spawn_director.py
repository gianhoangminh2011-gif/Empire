"""Event-driven dynamic NPC spawn director using only the `world.bot_spawn` RNG stream."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from empire.bots.id_generator import next_bot_id
from empire.core.random_streams import RandomStreams

if TYPE_CHECKING:
    from empire.world.engine import WorldState

BOT_SPAWN_STREAM = "world.bot_spawn"


@dataclass(frozen=True, slots=True)
class SpawnTriggerEvent:
    """Immutable world trigger evaluated by the spawn director."""

    tick: int
    event_type: str
    region_id: str = "capital"


@dataclass(frozen=True, slots=True)
class SpawnRule:
    """Rule mapping a trigger event to a probabilistic or guaranteed bot spawn."""

    event_type: str
    role: str
    chance: float = 1.0
    max_alive_for_role: int | None = None

    def __post_init__(self) -> None:
        if not self.event_type:
            raise ValueError("event_type must be non-empty")
        if not self.role:
            raise ValueError("role must be non-empty")
        if not (0.0 <= self.chance <= 1.0):
            raise ValueError(f"chance must be in [0.0, 1.0], got {self.chance}")
        if self.max_alive_for_role is not None and self.max_alive_for_role < 0:
            raise ValueError(f"max_alive_for_role must be >= 0, got {self.max_alive_for_role}")


@dataclass(frozen=True, slots=True)
class SpawnDecision:
    """Deterministic spawn request emitted for downstream gatekeeper (`spawn_bot`)."""

    bot_id: str
    role: str
    tick: int
    source_event: str
    region_id: str


def evaluate_spawn_events(
    state: WorldState,
    events: tuple[SpawnTriggerEvent, ...],
    rules: tuple[SpawnRule, ...],
) -> tuple[tuple[SpawnDecision, ...], WorldState]:
    """Evaluate triggers in canonical sorted order using only `world.bot_spawn`.

    Never mutates `state`, `BotRoster`, or `world.crisis` / `world.treason` streams.
    Callers apply each `SpawnDecision` through the existing `spawn_bot()` gatekeeper
    so resource, gatherer-first, and population-cap invariants remain enforced.
    """
    ordered_events = sorted(
        events,
        key=lambda ev: (ev.tick, ev.event_type, ev.region_id),
    )
    ordered_rules = sorted(
        rules,
        key=lambda r: (r.event_type, r.role),
    )

    streams = RandomStreams(seed=state.seed, stream_cursors=state.stream_cursors)
    role_counts: dict[str, int] = {}
    for bot in state.roster.all_bots():
        if bot.alive:
            role_counts[bot.role] = role_counts.get(bot.role, 0) + 1

    decisions: list[SpawnDecision] = []
    current_state = state

    for ev in ordered_events:
        for rule in ordered_rules:
            if rule.event_type != ev.event_type:
                continue
            if rule.max_alive_for_role is not None and role_counts.get(rule.role, 0) >= rule.max_alive_for_role:
                continue
            roll, streams = streams.next_float(BOT_SPAWN_STREAM)
            if roll >= rule.chance:
                continue
            bot_id, current_state = next_bot_id(current_state)
            decisions.append(
                SpawnDecision(
                    bot_id=bot_id,
                    role=rule.role,
                    tick=ev.tick,
                    source_event=ev.event_type,
                    region_id=ev.region_id,
                )
            )
            role_counts[rule.role] = role_counts.get(rule.role, 0) + 1

    final_state = replace(current_state, stream_cursors=streams.stream_cursors)
    return tuple(decisions), final_state
