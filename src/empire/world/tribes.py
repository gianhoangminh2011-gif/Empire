"""Immutable frontier barbarian tribes, captives (POWs), and treason mechanics.

Represented as tasteful grand-strategy abstractions (raids, dread/unrest pressure,
captive handling decisions, and loyalty/defection risk) without graphic depictions.
"""

import random
from dataclasses import dataclass, replace
from typing import Literal

CaptiveAction = Literal["assimilate", "ransom", "release"]
TreasonOutcome = Literal["none", "gold_leak", "intel_leak", "defection"]


@dataclass(frozen=True, slots=True)
class FrontierTribe:
    tribe_id: str
    name: str
    strength: int
    dread_unrest_per_day: float = 0.6
    raid_interval_days: int = 18
    raid_food_loss: int = 12
    active: bool = True


def tick_frontier_tribe(
    tribe: FrontierTribe,
    day: int,
) -> tuple[FrontierTribe, float, int, str | None]:
    """Return (tribe, unrest_delta, food_stolen, event_note)."""
    if not tribe.active or tribe.strength <= 0:
        return replace(tribe, active=False, strength=0), 0.0, 0, None

    if day > 0 and day % tribe.raid_interval_days == 0:
        return (
            tribe,
            tribe.dread_unrest_per_day + 2.0,
            tribe.raid_food_loss,
            f"Tộc {tribe.name} tập kích biên cương (-{tribe.raid_food_loss} lương thực).",
        )
    return tribe, tribe.dread_unrest_per_day, 0, None


def raid_frontier_tribe(
    tribe: FrontierTribe,
    attacker_soldiers: int,
    *,
    early_modern_bonus: bool = False,
) -> tuple[FrontierTribe, int, int, str]:
    """Attack a frontier tribe; returns (updated_tribe, captives_taken, gold_looted, note)."""
    if not tribe.active:
        return tribe, 0, 0, f"Tộc {tribe.name} đã bị dẹp yên từ trước."
    if attacker_soldiers <= 0:
        return tribe, 0, 0, "Cần ít nhất 1 Soldier để tập kích tộc biên cương."

    damage = attacker_soldiers * 9 + (10 if early_modern_bonus else 0)
    new_strength = max(0, tribe.strength - damage)
    captives_taken = min(4, max(1, damage // 8))

    if new_strength == 0:
        return (
            replace(tribe, strength=0, active=False),
            captives_taken,
            60,
            f"Đã dẹp yên tộc {tribe.name}: thu +60 vàng và bắt {captives_taken} tù binh.",
        )
    return (
        replace(tribe, strength=new_strength),
        captives_taken,
        0,
        f"Đẩy lùi tộc {tribe.name} (còn {new_strength} lực lượng), bắt {captives_taken} tù binh.",
    )


@dataclass(frozen=True, slots=True)
class CaptivePool:
    count: int = 0
    ransom_gold_each: int = 35

    def add(self, amount: int) -> "CaptivePool":
        if amount < 0:
            raise ValueError("Số lượng tù binh thêm vào không được âm.")
        return replace(self, count=self.count + amount)


def handle_captives(
    pool: CaptivePool,
    action: CaptiveAction,
    amount: int = 1,
) -> tuple[CaptivePool, int, float, int, float, str]:
    """Handle captives.

    Returns (new_pool, gold_gain, unrest_delta, trust_delta, treason_risk_delta, note).
    """
    if amount <= 0 or pool.count < amount:
        return pool, 0, 0.0, 0, 0.0, "Không đủ tù binh để thực hiện hành động."

    new_pool = replace(pool, count=pool.count - amount)

    if action == "assimilate":
        return (
            new_pool,
            0,
            3.0 * amount,
            0,
            12.0 * amount,
            f"Thu phục {amount} tù binh (tăng bất mãn và nguy cơ nội gián).",
        )
    if action == "ransom":
        gold = amount * pool.ransom_gold_each
        return (
            new_pool,
            gold,
            0.0,
            0,
            0.0,
            f"Đòi tiền chuộc {amount} tù binh (+{gold} vàng).",
        )
    # release
    return (
        new_pool,
        0,
        -4.0 * amount,
        6 * amount,
        0.0,
        f"Thả tự do {amount} tù binh (+{6 * amount} uy tín, giảm bất mãn).",
    )


@dataclass(frozen=True, slots=True)
class TreasonCheck:
    governor_ambition: float
    governor_loyalty: float
    assimilated_captives: int
    security_investment: float = 0.0  # 0.0 -> 30.0

    @property
    def risk_percent(self) -> float:
        gap = max(0.0, self.governor_ambition - self.governor_loyalty)
        raw = gap * 0.8 + self.assimilated_captives * 12.0 - self.security_investment
        return round(max(0.0, min(100.0, raw)), 1)


def evaluate_treason(
    check: TreasonCheck,
    rng: random.Random,
) -> tuple[TreasonOutcome, str | None]:
    """Deterministically evaluate treason risk for a cycle."""
    risk = check.risk_percent
    if risk < 40.0:
        return "none", None

    roll = rng.random() * 100.0
    if roll >= risk:
        return "none", None

    if check.assimilated_captives > 0 and risk >= 60.0:
        return "defection", "PHẢN QUỐC: nội gián cựu tù binh mang tin tình báo đào tẩu!"
    if risk >= 55.0:
        return "intel_leak", "Rò rỉ tình báo quân sự ra bên ngoài!"
    return "gold_leak", "Phát hiện thất thoát vàng do tham nhũng nội bộ!"
