"""Factory constructing deterministic NPC and future Faction bots."""

from __future__ import annotations

from types import MappingProxyType
from typing import Any

from eal.bots.core.bot import Bot, BotStatus, BotTier
from eal.bots.core.bot_id_generator import BotIdGenerator


class BotFactory:
    def __init__(self, id_generator: BotIdGenerator) -> None:
        self._id_gen = id_generator

    @property
    def id_generator(self) -> BotIdGenerator:
        return self._id_gen

    def create(
        self,
        *,
        tier: BotTier,
        bot_type: str,
        owner_id: str,
        location_id: str,
        turn: int,
        status: BotStatus = BotStatus.ACTIVE,
        metadata: dict[str, Any] | None = None,
    ) -> Bot:
        bot_id = self._id_gen.next_id(turn)
        return Bot(
            bot_id=bot_id,
            tier=tier,
            bot_type=bot_type,
            owner_id=owner_id,
            location_id=location_id,
            spawn_turn=turn,
            status=status,
            last_active_turn=turn if status is BotStatus.ACTIVE else 0,
            metadata=MappingProxyType(dict(metadata or {})),
        )
