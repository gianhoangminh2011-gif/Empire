"""Thin deterministic query/update adapter wrapping `empire.agents.roster.BotRoster`."""

from __future__ import annotations

from typing import Callable

from empire.agents.roster import BotRecord, BotRoster
from empire.bots.lifecycle import BotActivityState, activity_state


class BotRegistry:
    """Deterministic ordered view over an immutable `BotRoster` (no duplicate storage)."""

    def __init__(self, roster: BotRoster) -> None:
        self._roster = roster

    @property
    def roster(self) -> BotRoster:
        return self._roster

    def get(self, bot_id: str) -> BotRecord | None:
        return self._roster.get(bot_id)

    def all_sorted(self) -> tuple[BotRecord, ...]:
        return tuple(sorted(self._roster.all_bots(), key=lambda bot: bot.bot_id))

    def alive_sorted(self) -> tuple[BotRecord, ...]:
        return tuple(bot for bot in self.all_sorted() if bot.alive)

    def active_sorted(self) -> tuple[BotRecord, ...]:
        return tuple(
            bot
            for bot in self.all_sorted()
            if activity_state(bot) is BotActivityState.ACTIVE
        )

    def by_role(self, role: str, *, only_alive: bool = True) -> tuple[BotRecord, ...]:
        return tuple(
            sorted(
                self._roster.by_role(role, only_alive=only_alive),
                key=lambda bot: bot.bot_id,
            )
        )

    def tick_active(self, tick: int, handler: Callable[[BotRecord, int], None]) -> int:
        """Invoke `handler` only for ACTIVE bots in deterministic `bot_id` order."""
        processed = 0
        for bot in self.active_sorted():
            handler(bot, tick)
            processed += 1
        return processed
