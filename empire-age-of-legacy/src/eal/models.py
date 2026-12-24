"""Immutable, integer-authoritative domain models for EMPIRE: AGE OF LEGACY."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class ResourceType(StrEnum):
    FOOD = "food"
    WOOD = "wood"
    STONE = "stone"
    IRON = "iron"
    GOLD = "gold"
    KNOWLEDGE = "knowledge"


@dataclass(frozen=True, slots=True)
class ResourceStock:
    """Non-negative integer resource pool (fixed-point reproducibility)."""

    food: int = 0
    wood: int = 0
    stone: int = 0
    iron: int = 0
    gold: int = 0
    knowledge: int = 0

    def __post_init__(self) -> None:
        for rt in ResourceType:
            val = getattr(self, rt.value)
            if not isinstance(val, int) or val < 0:
                raise ValueError(f"Resource '{rt.value}' must be a non-negative int, got {val!r}")

    def can_afford(self, cost: ResourceStock) -> bool:
        return all(getattr(self, rt.value) >= getattr(cost, rt.value) for rt in ResourceType)

    def add(self, delta: ResourceStock) -> ResourceStock:
        return ResourceStock(
            food=self.food + delta.food,
            wood=self.wood + delta.wood,
            stone=self.stone + delta.stone,
            iron=self.iron + delta.iron,
            gold=self.gold + delta.gold,
            knowledge=self.knowledge + delta.knowledge,
        )

    def spend(self, cost: ResourceStock) -> ResourceStock:
        if not self.can_afford(cost):
            raise ValueError("Insufficient resources")
        return ResourceStock(
            food=self.food - cost.food,
            wood=self.wood - cost.wood,
            stone=self.stone - cost.stone,
            iron=self.iron - cost.iron,
            gold=self.gold - cost.gold,
            knowledge=self.knowledge - cost.knowledge,
        )

    def apply_net(self, production: ResourceStock, consumption: ResourceStock) -> tuple[ResourceStock, tuple[str, ...]]:
        """Apply R(t+1) = R(t) + P(t) - C(t), clamping at 0 and reporting shortages."""
        shortages: list[str] = []
        values: dict[str, int] = {}
        for rt in ResourceType:
            name = rt.value
            nxt = getattr(self, name) + getattr(production, name) - getattr(consumption, name)
            if nxt < 0:
                shortages.append(name)
                nxt = 0
            values[name] = nxt
        return ResourceStock(**values), tuple(shortages)


BUILDING_COSTS: dict[str, ResourceStock] = {
    "farm": ResourceStock(wood=20, gold=10),
    "lumber_camp": ResourceStock(wood=10, gold=10),
    "quarry": ResourceStock(wood=25, gold=15),
    "iron_mine": ResourceStock(wood=30, stone=15, gold=20),
    "market": ResourceStock(wood=25, stone=15, gold=25),
    "workshop": ResourceStock(wood=30, stone=20, iron=10, gold=30),
    "academy": ResourceStock(wood=35, stone=25, gold=40),
    "housing": ResourceStock(wood=20, stone=10),
}

BUILDING_OUTPUT: dict[str, ResourceStock] = {
    "farm": ResourceStock(food=12),
    "lumber_camp": ResourceStock(wood=8),
    "quarry": ResourceStock(stone=6),
    "iron_mine": ResourceStock(iron=4),
    "market": ResourceStock(gold=10),
    "workshop": ResourceStock(wood=3, stone=3, iron=2),
    "academy": ResourceStock(knowledge=6),
    "housing": ResourceStock(),
}


@dataclass(frozen=True, slots=True)
class Settlement:
    settlement_id: str
    owner_id: str
    name: str
    population: int = 20
    housing_capacity: int = 40
    satisfaction: int = 75
    buildings: tuple[str, ...] = ("farm", "housing")

    def __post_init__(self) -> None:
        if self.population < 0 or self.housing_capacity < 0:
            raise ValueError("population and housing_capacity must be non-negative")
        if not (0 <= self.satisfaction <= 100):
            raise ValueError("satisfaction must be within [0, 100]")


@dataclass(frozen=True, slots=True)
class Empire:
    empire_id: str
    name: str
    faction_id: str
    resources: ResourceStock
    government: str = "council"
    tax_rate: int = 15
    active_research: str | None = "basic_agriculture"
    technologies: frozenset[str] = field(default_factory=frozenset)
    settlement_ids: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not (0 <= self.tax_rate <= 60):
            raise ValueError("tax_rate must be within [0, 60]")


@dataclass(frozen=True, slots=True)
class HistoricalEvent:
    turn: int
    event_type: str
    entity_id: str
    summary: str


@dataclass(frozen=True, slots=True)
class GameState:
    schema_version: int
    seed: int
    turn: int
    empires: tuple[Empire, ...]
    settlements: tuple[Settlement, ...]
    history: tuple[HistoricalEvent, ...] = ()
    world_rng_step: int = 0
    economy_rng_step: int = 0
    ai_rng_step: int = 0
    events_rng_step: int = 0
