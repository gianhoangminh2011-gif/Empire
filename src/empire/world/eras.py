"""Season clock, era configs, and hard tech ceiling (no WMDs/modern super-weapons)."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal, Mapping

EraName = Literal["ancient", "medieval", "early_modern"]
ALLOWED_ERAS: frozenset[str] = frozenset({"ancient", "medieval", "early_modern"})

BANNED_CAPABILITY_TAGS: frozenset[str] = frozenset({
    "wmd",
    "nuclear",
    "aircraft_carrier",
    "modern_air",
    "missile",
    "chemical_bio_weapon",
})


@dataclass(frozen=True, slots=True)
class SeasonConfig:
    days_per_season: int = 540  # ~1.5 năm lịch sử
    ticks_per_day: int = 1      # 1 tick = 1 ngày game

    @property
    def max_ticks(self) -> int:
        return self.days_per_season * self.ticks_per_day

    def current_day(self, tick: int) -> int:
        return (tick // self.ticks_per_day) + 1


@dataclass(frozen=True, slots=True)
class EraConfig:
    name: EraName
    fort_defense_multiplier: float
    ambush_terrain_bonus: float
    commander_loss_morale_drop: float
    supply_cut_attrition: float
    artillery_armor_pierce: float
    max_doctrine_slots: int


ERA_CONFIGS: Mapping[EraName, EraConfig] = MappingProxyType({
    "ancient": EraConfig(
        name="ancient",
        fort_defense_multiplier=1.15,
        ambush_terrain_bonus=1.50,
        commander_loss_morale_drop=0.45,
        supply_cut_attrition=0.05,
        artillery_armor_pierce=0.0,
        max_doctrine_slots=2,
    ),
    "medieval": EraConfig(
        name="medieval",
        fort_defense_multiplier=2.20,
        ambush_terrain_bonus=1.20,
        commander_loss_morale_drop=0.25,
        supply_cut_attrition=0.18,
        artillery_armor_pierce=0.10,
        max_doctrine_slots=3,
    ),
    "early_modern": EraConfig(
        name="early_modern",
        fort_defense_multiplier=1.30,
        ambush_terrain_bonus=1.10,
        commander_loss_morale_drop=0.20,
        supply_cut_attrition=0.22,
        artillery_armor_pierce=0.65,
        max_doctrine_slots=4,
    ),
})


@dataclass(frozen=True, slots=True)
class TechSpec:
    tech_id: str
    era: str
    tags: frozenset[str] = frozenset()


def validate_tech_spec(spec: TechSpec) -> None:
    if spec.era not in ALLOWED_ERAS:
        raise ValueError(f"Công nghệ {spec.tech_id} vượt trần kỷ nguyên cho phép: {spec.era}.")
    forbidden = spec.tags & BANNED_CAPABILITY_TAGS
    if forbidden:
        raise ValueError(
            f"Công nghệ {spec.tech_id} vi phạm luật cấm: {', '.join(sorted(forbidden))}."
        )
