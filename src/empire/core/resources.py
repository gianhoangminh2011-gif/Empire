"""Immutable empire resource containers and baseline spawn costs."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True, slots=True)
class Resources:
    food: int = 0
    wood: int = 0
    stone: int = 0
    gold: int = 0

    def __post_init__(self) -> None:
        if any(v < 0 for v in (self.food, self.wood, self.stone, self.gold)):
            raise ValueError("Tài nguyên không được âm.")

    def can_afford(self, cost: "Resources") -> bool:
        return (
            self.food >= cost.food
            and self.wood >= cost.wood
            and self.stone >= cost.stone
            and self.gold >= cost.gold
        )

    def spend(self, cost: "Resources") -> "Resources":
        if not self.can_afford(cost):
            raise ValueError(f"Không đủ nguyên liệu: cần {cost}, hiện có {self}.")
        return Resources(
            food=self.food - cost.food,
            wood=self.wood - cost.wood,
            stone=self.stone - cost.stone,
            gold=self.gold - cost.gold,
        )

    def add(self, delta: "Resources") -> "Resources":
        return Resources(
            food=self.food + delta.food,
            wood=self.wood + delta.wood,
            stone=self.stone + delta.stone,
            gold=self.gold + delta.gold,
        )


INITIAL_RESOURCES = Resources(food=160, wood=100, stone=40, gold=80)

SPAWN_COSTS: Mapping[str, Resources] = MappingProxyType({
    "gatherer": Resources(food=25, wood=10),
    "builder": Resources(food=30, wood=25, stone=5),
    "scout": Resources(food=20, wood=10, gold=10),
    "soldier": Resources(food=35, wood=15, gold=25),
    "merchant": Resources(food=30, wood=20, gold=30),
    "scholar": Resources(food=40, wood=20, gold=45),
    "governor": Resources(food=50, wood=40, stone=20, gold=60),
})

ALLOWED_ROLES: frozenset[str] = frozenset(SPAWN_COSTS.keys())
