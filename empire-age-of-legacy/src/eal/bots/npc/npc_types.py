"""World NPC types and deterministic spawn rules."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class NpcType(StrEnum):
    CITIZEN = "citizen"
    MERCHANT = "merchant"
    GUARD = "guard"
    COURIER = "courier"
    TRANSPORT = "transport"


@dataclass(frozen=True, slots=True)
class SpawnRule:
    event_type: str
    npc_type: NpcType
    count: int = 1
    max_per_location: int = 50


DEFAULT_NPC_SPAWN_RULES: tuple[SpawnRule, ...] = (
    SpawnRule("settlement_growth", NpcType.CITIZEN, count=1, max_per_location=100),
    SpawnRule("construction:market", NpcType.MERCHANT, count=2, max_per_location=20),
    SpawnRule("construction:port", NpcType.TRANSPORT, count=1, max_per_location=15),
    SpawnRule("war_declared", NpcType.GUARD, count=3, max_per_location=60),
)
