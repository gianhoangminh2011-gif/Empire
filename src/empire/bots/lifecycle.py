"""Lifecycle helpers operating directly on `empire.agents.roster.BotRecord`."""

from __future__ import annotations

from dataclasses import replace
from enum import Enum

from empire.agents.roster import BotRecord, BotRoster


class BotActivityState(str, Enum):
    """Derived runtime activity state of a `BotRecord` (no extra dataclass needed)."""

    ACTIVE = "active"
    IDLE = "idle"
    DEAD = "dead"


def activity_state(bot: BotRecord) -> BotActivityState:
    """Derive runtime activity state from `BotRecord.alive` and `current_task_id`."""
    if not bot.alive:
        return BotActivityState.DEAD
    if bot.current_task_id is not None:
        return BotActivityState.ACTIVE
    return BotActivityState.IDLE


def mark_dead(roster: BotRoster, bot_id: str) -> BotRoster:
    """Return a new `BotRoster` with `bot_id` marked dead and detached from any task."""
    bot = roster.get(bot_id)
    if bot is None:
        raise KeyError(f"Không tìm thấy bot: {bot_id}")
    if not bot.alive and bot.current_task_id is None:
        return roster
    return roster.update(replace(bot, alive=False, current_task_id=None))
