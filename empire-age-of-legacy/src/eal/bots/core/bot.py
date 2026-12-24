"""Immutable bot entity model and lifecycle state enum."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping


class BotTier(StrEnum):
    NPC = "npc"
    FACTION = "faction"


class BotStatus(StrEnum):
    CREATED = "created"
    ACTIVE = "active"
    IDLE = "idle"
    DESPAWNED = "despawned"


def _empty_meta() -> Mapping[str, Any]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class Bot:
    bot_id: str
    tier: BotTier
    bot_type: str
    owner_id: str
    location_id: str
    spawn_turn: int
    status: BotStatus = BotStatus.CREATED
    last_active_turn: int = 0
    metadata: Mapping[str, Any] = field(default_factory=_empty_meta)

    def to_dict(self) -> dict[str, Any]:
        return {
            "bot_id": self.bot_id,
            "tier": self.tier.value,
            "bot_type": self.bot_type,
            "owner_id": self.owner_id,
            "location_id": self.location_id,
            "spawn_turn": self.spawn_turn,
            "status": self.status.value,
            "last_active_turn": self.last_active_turn,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Bot:
        return cls(
            bot_id=str(data["bot_id"]),
            tier=BotTier(data["tier"]),
            bot_type=str(data["bot_type"]),
            owner_id=str(data["owner_id"]),
            location_id=str(data["location_id"]),
            spawn_turn=int(data["spawn_turn"]),
            status=BotStatus(data["status"]),
            last_active_turn=int(data["last_active_turn"]),
            metadata=MappingProxyType(dict(data.get("metadata", {}))),
        )
