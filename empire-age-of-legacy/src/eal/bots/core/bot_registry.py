"""Deterministic in-memory registry with snapshot/restore for campaign saves."""

from __future__ import annotations

from typing import Any

from eal.bots.core.bot import Bot, BotStatus
from eal.bots.core.bot_id_generator import BotIdGenerator
from eal.bots.core.bot_lifecycle import transition


class DuplicateBotIdError(ValueError):
    """Raised when registering an already existing bot_id."""


class BotRegistry:
    """Stores bots in deterministic insertion/ID order."""

    def __init__(self) -> None:
        self._bots: dict[str, Bot] = {}

    def register(self, bot: Bot) -> None:
        if bot.bot_id in self._bots:
            raise DuplicateBotIdError(f"Duplicate bot_id: {bot.bot_id}")
        self._bots[bot.bot_id] = bot

    def get(self, bot_id: str) -> Bot:
        return self._bots[bot_id]

    def set_status(self, bot_id: str, status: BotStatus, turn: int) -> Bot:
        updated = transition(self._bots[bot_id], status, turn)
        self._bots[bot_id] = updated
        return updated

    def all_bots(self) -> tuple[Bot, ...]:
        return tuple(self._bots[k] for k in sorted(self._bots))

    def active_bots(self) -> tuple[Bot, ...]:
        return tuple(b for b in self.all_bots() if b.status is BotStatus.ACTIVE)

    def by_location(self, location_id: str) -> tuple[Bot, ...]:
        return tuple(b for b in self.all_bots() if b.location_id == location_id and b.status is not BotStatus.DESPAWNED)

    def snapshot(self, id_gen: BotIdGenerator) -> dict[str, Any]:
        return {
            "id_generator": id_gen.snapshot(),
            "bots": [b.to_dict() for b in self.all_bots()],
        }

    @classmethod
    def from_snapshot(cls, data: dict[str, Any]) -> tuple[BotRegistry, BotIdGenerator]:
        reg = cls()
        for raw in data["bots"]:
            reg.register(Bot.from_dict(raw))
        id_gen = BotIdGenerator.from_snapshot(data["id_generator"])
        return reg, id_gen
