"""Event-driven activity scheduler that skips idle/despawned NPCs."""

from __future__ import annotations

from typing import Callable

from eal.bots.core.bot import Bot
from eal.bots.core.bot_registry import BotRegistry


class ActivityScheduler:
    """Updates only ACTIVE bots in deterministic ID order (skips IDLE/DESPAWNED)."""

    def __init__(self, registry: BotRegistry) -> None:
        self._registry = registry

    def tick_active(self, turn: int, handler: Callable[[Bot, int], None]) -> int:
        processed = 0
        for bot in self._registry.active_bots():
            handler(bot, turn)
            processed += 1
        return processed
