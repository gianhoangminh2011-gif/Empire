"""Immutable intrigue systems: ambition/power, assassination plots, retainers, and alliances."""

import random
from dataclasses import dataclass, replace
from typing import Literal

AmbitionStatus = Literal["loyal", "demanding", "siphoning", "coup"]
PlotOutcome = Literal[
    "pending", "success_hidden", "success_exposed", "failed_hidden", "failed_exposed"
]
TreatyKind = Literal["non_aggression", "trade_pact", "defensive", "coalition"]


@dataclass(frozen=True, slots=True)
class PowerState:
    bot_id: str
    ambition: float = 10.0
    loyalty: float = 80.0
    provinces_held: int = 1
    subordinates: int = 0

    @property
    def threat(self) -> float:
        return max(0.0, self.ambition - self.loyalty)

    @property
    def status(self) -> AmbitionStatus:
        t = self.threat
        if t >= 70.0:
            return "coup"
        if t >= 45.0:
            return "siphoning"
        if t >= 20.0:
            return "demanding"
        return "loyal"


def tick_power_dynamics(
    power: PowerState,
    *,
    won_major_battle: bool = False,
    rewarded: bool = False,
    stripped_power: bool = False,
    bribe_pressure: float = 0.0,
) -> tuple[PowerState, str | None]:
    ambition_delta = (
        power.provinces_held * 0.15
        + power.subordinates * 0.05
        + (4.0 if won_major_battle else 0.0)
    )
    loyalty_delta = -bribe_pressure
    if rewarded:
        loyalty_delta += 8.0
    if stripped_power:
        loyalty_delta -= 12.0

    updated = replace(
        power,
        ambition=max(0.0, min(100.0, power.ambition + ambition_delta)),
        loyalty=max(0.0, min(100.0, power.loyalty + loyalty_delta)),
    )

    msg: str | None = None
    if updated.status == "coup" and power.status != "coup":
        msg = f"{power.bot_id} phát động đảo chính!"
    elif updated.status == "siphoning" and power.status != "siphoning":
        msg = f"Nghi vấn {power.bot_id} đang giữ lại tài nguyên và cát cứ."
    elif updated.status == "demanding" and power.status != "demanding":
        msg = f"{power.bot_id} gửi yêu sách đòi thêm quyền hạn."
    return updated, msg


@dataclass(frozen=True, slots=True)
class AssassinationPlot:
    plot_id: str
    plotter_faction: str
    target_bot_id: str
    remaining_days: int
    agent_skill: float
    gold_spent: int
    target_security: float
    target_local_unrest: float
    target_confidants: int = 0
    use_deathsworn: bool = False


@dataclass(frozen=True, slots=True)
class AssassinationResult:
    plot_id: str
    target_bot_id: str
    outcome: PlotOutcome
    success_chance: float
    exposure_chance: float
    note: str


def resolve_assassination(
    plot: AssassinationPlot,
    rng: random.Random,
) -> AssassinationResult:
    if plot.remaining_days > 0:
        return AssassinationResult(
            plot.plot_id,
            plot.target_bot_id,
            "pending",
            0.0,
            0.0,
            f"Đang chuẩn bị âm mưu (còn {plot.remaining_days} ngày).",
        )

    eff_security = min(1.0, plot.target_security + plot.target_confidants * 0.12)
    eff_skill = min(1.0, plot.agent_skill + (0.25 if plot.use_deathsworn else 0.0))

    raw_success = (
        0.25
        + eff_skill * 0.40
        + min(0.20, plot.gold_spent / 500.0)
        + (plot.target_local_unrest / 100.0) * 0.15
        - eff_security * 0.50
    )
    success_chance = max(0.05, min(0.85, raw_success))

    exposure_cut = 0.35 if plot.use_deathsworn else 0.0
    raw_exposure = 0.20 + eff_security * 0.45 - eff_skill * 0.30 - exposure_cut
    exposure_chance = max(0.05, min(0.90, raw_exposure))

    succeeded = rng.random() < success_chance
    exposed = rng.random() < exposure_chance

    if succeeded and not exposed:
        outcome: PlotOutcome = "success_hidden"
        note = "Ám sát thành công, không để lại dấu vết."
    elif succeeded and exposed:
        outcome = "success_exposed"
        note = "Mục tiêu đã chết, nhưng âm mưu bị lộ!"
    elif not succeeded and not exposed:
        outcome = "failed_hidden"
        note = "Thất bại nhưng kịp rút lui an toàn."
    else:
        outcome = "failed_exposed"
        note = "Thất bại và bị lộ — uy tín sụt giảm nghiêm trọng!"

    return AssassinationResult(
        plot.plot_id, plot.target_bot_id, outcome, success_chance, exposure_chance, note
    )


@dataclass(frozen=True, slots=True)
class AllianceTreaty:
    treaty_id: str
    kind: TreatyKind
    members: frozenset[str]
    trust: float = 60.0
    signed_day: int = 1
    expires_day: int | None = None
    active: bool = True

    def is_expired(self, current_day: int) -> bool:
        return self.expires_day is not None and current_day >= self.expires_day


def tick_treaty(
    treaty: AllianceTreaty,
    current_day: int,
    *,
    helped_in_war: bool = False,
    refused_call: bool = False,
    exposed_plot: bool = False,
) -> tuple[AllianceTreaty, str | None]:
    if not treaty.active:
        return treaty, None
    if treaty.is_expired(current_day):
        return replace(treaty, active=False), f"Hiệp ước {treaty.treaty_id} đã hết hạn."

    delta = 0.0
    if helped_in_war:
        delta += 15.0
    if refused_call:
        delta -= 25.0
    if exposed_plot:
        delta -= 40.0

    new_trust = max(0.0, min(100.0, treaty.trust + delta))
    if new_trust <= 15.0:
        return replace(treaty, trust=new_trust, active=False), (
            f"Liên minh {treaty.treaty_id} tan rã do mất lòng tin!"
        )
    return replace(treaty, trust=new_trust), None
