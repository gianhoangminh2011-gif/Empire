"""Event-driven NPC spawner and director (never mutates GameState directly)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from eal.bots.core.bot import Bot, BotStatus, BotTier
from eal.bots.core.bot_factory import BotFactory
from eal.bots.core.bot_registry import BotRegistry
from eal.bots.npc.npc_types import DEFAULT_NPC_SPAWN_RULES, NpcType, SpawnRule


@dataclass(frozen=True, slots=True)
class WorldEvent:
    turn: int
    event_type: str
    owner_id: str
    location_id: str
    payload: dict[str, Any] | None = None


class NpcSpawner:
    def __init__(self, factory: BotFactory, registry: BotRegistry) -> None:
        self._factory = factory
        self._registry = registry

    def spawn_npc(
        self,
        *,
        npc_type: NpcType,
        owner_id: str,
        location_id: str,
        turn: int,
        status: BotStatus = BotStatus.ACTIVE,
        metadata: dict[str, Any] | None = None,
    ) -> Bot:
        bot = self._factory.create(
            tier=BotTier.NPC,
            bot_type=npc_type.value,
            owner_id=owner_id,
            location_id=location_id,
            turn=turn,
            status=status,
            metadata=metadata,
        )
        self._registry.register(bot)
        return bot


class NpcDirector:
    """Evaluates WorldEvents in stable sorted order against SpawnRules."""

    def __init__(
        self,
        spawner: NpcSpawner,
        registry: BotRegistry,
        rules: tuple[SpawnRule, ...] = DEFAULT_NPC_SPAWN_RULES,
    ) -> None:
        self._spawner = spawner
        self._registry = registry
        self._rules = rules

    def handle_events(self, events: tuple[WorldEvent, ...]) -> tuple[Bot, ...]:
        ordered = sorted(events, key=lambda e: (e.turn, e.event_type, e.owner_id, e.location_id))
        spawned: list[Bot] = []
        for ev in ordered:
            for rule in self._rules:
                if rule.event_type != ev.event_type:
                    continue
                existing = sum(
                    1
                    for b in self._registry.by_location(ev.location_id)
                    if b.bot_type == rule.npc_type.value
                )
                allowed = max(0, min(rule.count, rule.max_per_location - existing))
                for _ in range(allowed):
                    spawned.append(
                        self._spawner.spawn_npc(
                            npc_type=rule.npc_type,
                            owner_id=ev.owner_id,
                            location_id=ev.location_id,
                            turn=ev.turn,
                            metadata={"source_event": ev.event_type},
                        )
                    )
        return tuple(spawned)
