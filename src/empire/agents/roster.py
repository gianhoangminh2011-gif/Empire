"""Immutable bot roster and atomic spawn gatekeeper."""

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Mapping

from empire.core.allegiance import Allegiance
from empire.core.resources import SPAWN_COSTS, Resources
from empire.core.stats import BASE_ROLE_STATS, BotStats


@dataclass(frozen=True, slots=True)
class BotRecord:
    bot_id: str
    role: str
    stats: BotStats
    allegiance: Allegiance = Allegiance()
    alive: bool = True
    current_task_id: str | None = None
    completed_tasks: int = 0
    survival_ticks: int = 0
    last_upgrade_tick: int = -10_000


@dataclass(frozen=True, slots=True)
class BotSpawnedEvent:
    bot_id: str
    role: str
    tick: int
    cost: Resources
    remaining: Resources


def _empty_bots() -> Mapping[str, BotRecord]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class BotRoster:
    max_population: int
    _bots: Mapping[str, BotRecord] = field(default_factory=_empty_bots)

    @property
    def count(self) -> int:
        return len(self._bots)

    @property
    def alive_count(self) -> int:
        return sum(1 for bot in self._bots.values() if bot.alive)

    def all_bots(self) -> tuple[BotRecord, ...]:
        return tuple(self._bots.values())

    def get(self, bot_id: str) -> BotRecord | None:
        return self._bots.get(bot_id)

    def add(self, bot: BotRecord) -> "BotRoster":
        if bot.bot_id in self._bots:
            raise ValueError(f"bot_id đã tồn tại: {bot.bot_id}")
        if self.alive_count >= self.max_population:
            raise ValueError(f"Kho đã đầy ({self.alive_count}/{self.max_population}).")
        new_map = dict(self._bots)
        new_map[bot.bot_id] = bot
        return BotRoster(max_population=self.max_population, _bots=MappingProxyType(new_map))

    def update(self, bot: BotRecord) -> "BotRoster":
        if bot.bot_id not in self._bots:
            raise KeyError(f"Không tìm thấy bot: {bot.bot_id}")
        new_map = dict(self._bots)
        new_map[bot.bot_id] = bot
        return BotRoster(max_population=self.max_population, _bots=MappingProxyType(new_map))

    def by_role(self, role: str, *, only_alive: bool = True) -> tuple[BotRecord, ...]:
        return tuple(
            bot
            for bot in self._bots.values()
            if bot.role == role and (not only_alive or bot.alive)
        )

    def idle_by_role(self, role: str) -> tuple[BotRecord, ...]:
        return tuple(
            bot
            for bot in self._bots.values()
            if bot.role == role and bot.alive and bot.current_task_id is None
        )

    def tick_survival(self) -> "BotRoster":
        new_map = {
            bid: replace(bot, survival_ticks=bot.survival_ticks + 1) if bot.alive else bot
            for bid, bot in self._bots.items()
        }
        return BotRoster(max_population=self.max_population, _bots=MappingProxyType(new_map))


def spawn_bot(
    *,
    bot_id: str,
    role: str,
    current_tick: int,
    inventory: Resources,
    roster: BotRoster,
    enforce_gatherer_first: bool = True,
) -> tuple[Resources, BotRoster, BotSpawnedEvent | None, str | None]:
    cost = SPAWN_COSTS.get(role)
    if cost is None:
        return inventory, roster, None, f"Role không hợp lệ: {role}."

    if enforce_gatherer_first and not roster.by_role("gatherer") and role != "gatherer":
        return inventory, roster, None, "Chưa có gatherer nào — bắt buộc spawn gatherer trước."

    if roster.get(bot_id) is not None:
        return inventory, roster, None, f"Trùng bot_id: {bot_id}."

    if roster.alive_count >= roster.max_population:
        return inventory, roster, None, f"Đạt giới hạn dân số ({roster.alive_count}/{roster.max_population})."

    if not inventory.can_afford(cost):
        return inventory, roster, None, f"Thiếu nguyên liệu để spawn {role}."

    new_inventory = inventory.spend(cost)
    new_bot = BotRecord(bot_id=bot_id, role=role, stats=BASE_ROLE_STATS[role])
    new_roster = roster.add(new_bot)
    event = BotSpawnedEvent(
        bot_id=bot_id,
        role=role,
        tick=current_tick,
        cost=cost,
        remaining=new_inventory,
    )
    return new_inventory, new_roster, event, None
