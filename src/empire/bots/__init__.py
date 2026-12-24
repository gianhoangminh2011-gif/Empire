"""Dynamic Bot Spawning layer built directly on top of `BotRecord` and `BotRoster`.

No parallel `Bot` dataclass is introduced; `empire.agents.roster` remains the
single source of truth for bot records and roster capacity invariants.
"""

from empire.bots.id_generator import format_bot_id, next_bot_id
from empire.bots.lifecycle import BotActivityState, activity_state, mark_dead
from empire.bots.registry import BotRegistry
from empire.bots.spawn_director import (
    BOT_SPAWN_STREAM,
    SpawnDecision,
    SpawnRule,
    SpawnTriggerEvent,
    evaluate_spawn_events,
)

__all__ = [
    "BOT_SPAWN_STREAM",
    "BotActivityState",
    "BotRegistry",
    "SpawnDecision",
    "SpawnRule",
    "SpawnTriggerEvent",
    "activity_state",
    "evaluate_spawn_events",
    "format_bot_id",
    "mark_dead",
    "next_bot_id",
]
