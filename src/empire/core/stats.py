"""Immutable bot statistics and strict upgrade gatekeeper."""

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Literal, Mapping

StatName = Literal["max_hp", "attack", "speed", "carry_capacity"]


def _empty_mapping() -> Mapping[str, float]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class BotStats:
    max_hp: int
    attack: int
    speed: float
    carry_capacity: int
    traits: frozenset[str] = frozenset()
    bonuses: Mapping[str, float] = field(default_factory=_empty_mapping)


@dataclass(frozen=True, slots=True)
class UpgradeRule:
    stat: StatName
    step: int | float
    hard_cap: int | float
    min_completed_tasks: int
    min_survival_ticks: int
    gold_cost: int
    cooldown_ticks: int


@dataclass(frozen=True, slots=True)
class StatUpgradeEvent:
    bot_id: str
    tick: int
    stat: StatName
    old_value: int | float
    new_value: int | float
    gold_spent: int


BASE_ROLE_STATS: Mapping[str, BotStats] = MappingProxyType({
    "gatherer": BotStats(max_hp=80, attack=4, speed=1.1, carry_capacity=20),
    "builder": BotStats(max_hp=90, attack=6, speed=1.0, carry_capacity=15),
    "scout": BotStats(max_hp=70, attack=8, speed=1.8, carry_capacity=10),
    "soldier": BotStats(max_hp=120, attack=18, speed=1.2, carry_capacity=8),
    "merchant": BotStats(max_hp=80, attack=5, speed=1.3, carry_capacity=40),
    "scholar": BotStats(max_hp=65, attack=3, speed=0.9, carry_capacity=5),
    "governor": BotStats(max_hp=110, attack=10, speed=1.0, carry_capacity=10),
})


def request_stat_upgrade(
    *,
    bot_id: str,
    stats: BotStats,
    completed_tasks: int,
    survival_ticks: int,
    last_upgrade_tick: int,
    rule: UpgradeRule,
    current_tick: int,
    empire_gold: int,
) -> tuple[BotStats | None, StatUpgradeEvent | None, str | None]:
    current_val = getattr(stats, rule.stat)

    if current_val >= rule.hard_cap:
        return None, None, "Đã chạm giới hạn tối đa của stat này."
    if completed_tasks < rule.min_completed_tasks:
        return None, None, f"Chưa đủ nhiệm vụ ({completed_tasks}/{rule.min_completed_tasks})."
    if survival_ticks < rule.min_survival_ticks:
        return None, None, f"Chưa đủ kinh nghiệm sinh tồn ({survival_ticks}/{rule.min_survival_ticks})."
    if current_tick - last_upgrade_tick < rule.cooldown_ticks:
        return None, None, "Đang trong thời gian hồi nâng cấp."
    if empire_gold < rule.gold_cost:
        return None, None, f"Thiếu vàng ({empire_gold}/{rule.gold_cost})."

    new_val = min(current_val + rule.step, rule.hard_cap)
    new_stats = replace(stats, **{rule.stat: new_val})
    event = StatUpgradeEvent(
        bot_id=bot_id,
        tick=current_tick,
        stat=rule.stat,
        old_value=current_val,
        new_value=new_val,
        gold_spent=rule.gold_cost,
    )
    return new_stats, event, None
