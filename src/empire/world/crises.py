"""Immutable crisis systems: assimilation unrest/rebellion, famine, and plague."""

from dataclasses import dataclass, replace
from typing import Literal

StabilityLevel = Literal["stable", "unrest", "critical", "rebellion"]


@dataclass(frozen=True, slots=True)
class AssimilationState:
    doctrine_id: str
    origin_faction: str
    remaining_days: int
    unrest: float = 15.0
    garrison_soldiers: int = 0
    supply_ok: bool = True
    governor_skill_level: int = 1
    foreign_agitation: float = 0.0

    @property
    def status(self) -> StabilityLevel:
        if self.unrest >= 100.0:
            return "rebellion"
        if self.unrest >= 80.0:
            return "critical"
        if self.unrest >= 50.0:
            return "unrest"
        return "stable"


def tick_assimilation(
    state: AssimilationState,
    *,
    overextension_count: int,
    diplomat_pacify: float = 0.0,
) -> tuple[AssimilationState, str | None]:
    delta_unrest = state.foreign_agitation + max(0, overextension_count - 1) * 1.2
    if not state.supply_ok:
        delta_unrest += 2.5

    delta_unrest -= state.garrison_soldiers * 0.4
    delta_unrest -= state.governor_skill_level * 0.6
    delta_unrest -= diplomat_pacify

    new_unrest = max(0.0, min(100.0, state.unrest + delta_unrest))

    if new_unrest >= 100.0:
        return (
            replace(state, unrest=new_unrest),
            f"Phản loạn nổ ra tại vùng {state.origin_faction}!",
        )
    if new_unrest >= 80.0:
        return (
            replace(state, unrest=new_unrest),
            f"Cảnh báo đỏ: {state.origin_faction} sắp nổi dậy.",
        )

    progress = 1 if new_unrest < 50.0 else 0
    new_days = max(0, state.remaining_days - progress)
    event = f"Đã đồng hóa xong {state.origin_faction}!" if new_days == 0 else None
    return replace(state, unrest=new_unrest, remaining_days=new_days), event


@dataclass(frozen=True, slots=True)
class RegionHealth:
    region_id: str
    population: int
    carrying_capacity: int
    starvation_days: int = 0
    plague_days_left: int = 0
    plague_severity: float = 0.0
    sanitation_level: float = 0.0


def tick_famine_and_plague(
    region: RegionHealth,
    *,
    food_available: bool,
    trade_from_infected: bool,
    rng_roll: float,
) -> tuple[RegionHealth, float, tuple[str, ...]]:
    events: list[str] = []
    unrest_delta = 0.0

    starvation = 0 if food_available else region.starvation_days + 1
    if starvation >= 5:
        unrest_delta += 3.0
        events.append(f"Nạn đói tại {region.region_id} (ngày thứ {starvation}).")

    plague_days = region.plague_days_left
    severity = region.plague_severity
    crowding = max(
        0.0,
        (region.population - region.carrying_capacity) / max(1, region.carrying_capacity),
    )

    if plague_days == 0:
        outbreak_chance = (
            crowding * 0.04
            + (0.03 if starvation >= 7 else 0.0)
            + (0.08 if trade_from_infected else 0.0)
            - region.sanitation_level * 0.05
        )
        if outbreak_chance > 0 and rng_roll < outbreak_chance:
            plague_days = 20
            severity = min(1.0, 0.35 + crowding * 0.3)
            events.append(f"Dịch bệnh bùng phát tại {region.region_id}!")
    else:
        plague_days = max(0, plague_days - 1)
        unrest_delta += 4.0 * severity
        if plague_days == 0:
            severity = 0.0
            events.append(f"Dịch bệnh tại {region.region_id} đã tạm lắng.")

    updated = replace(
        region,
        starvation_days=starvation,
        plague_days_left=plague_days,
        plague_severity=severity,
    )
    return updated, round(unrest_delta, 2), tuple(events)
