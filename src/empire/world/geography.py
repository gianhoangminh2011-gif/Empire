"""Immutable terrain profiles, chokepoints, and maritime trade routes."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal, Mapping

TerrainKind = Literal["river_valley", "plains", "forest", "mountain_pass", "coast", "sea"]


@dataclass(frozen=True, slots=True)
class TerrainProfile:
    kind: TerrainKind
    food_yield_mult: float
    ambush_mult: float
    fort_bonus: float
    move_cost: float
    chokepoint: bool = False


TERRAINS: Mapping[TerrainKind, TerrainProfile] = MappingProxyType({
    "river_valley": TerrainProfile("river_valley", 1.5, 0.9, 1.0, 1.0),
    "plains": TerrainProfile("plains", 1.0, 0.8, 0.9, 1.0),
    "forest": TerrainProfile("forest", 0.8, 1.4, 1.1, 1.5),
    "mountain_pass": TerrainProfile("mountain_pass", 0.4, 1.6, 1.8, 2.5, chokepoint=True),
    "coast": TerrainProfile("coast", 1.1, 1.0, 1.1, 1.1),
    "sea": TerrainProfile("sea", 0.2, 1.0, 1.0, 0.7),
})


@dataclass(frozen=True, slots=True)
class SeaRoute:
    route_id: str
    port_a: str
    port_b: str
    base_trade_value: float
    trade_bonus_mult: float = 2.0
    plague_spread_mult: float = 1.6
    blockaded: bool = False

    def daily_income(self, merchant_count: int) -> float:
        if self.blockaded or merchant_count <= 0:
            return 0.0
        return round(self.base_trade_value * self.trade_bonus_mult * merchant_count, 2)


def total_maritime_income(routes: tuple[SeaRoute, ...], merchant_count: int) -> float:
    return round(sum(route.daily_income(merchant_count) for route in routes), 2)
