"""Validated lifecycle state transitions for bots."""

from __future__ import annotations

from dataclasses import replace

from eal.bots.core.bot import Bot, BotStatus

_ALLOWED_TRANSITIONS: dict[BotStatus, frozenset[BotStatus]] = {
    BotStatus.CREATED: frozenset({BotStatus.ACTIVE, BotStatus.IDLE, BotStatus.DESPAWNED}),
    BotStatus.ACTIVE: frozenset({BotStatus.IDLE, BotStatus.DESPAWNED}),
    BotStatus.IDLE: frozenset({BotStatus.ACTIVE, BotStatus.DESPAWNED}),
    BotStatus.DESPAWNED: frozenset(),
}


class InvalidTransitionError(ValueError):
    """Raised on an illegal bot lifecycle transition."""


def transition(bot: Bot, target: BotStatus, turn: int) -> Bot:
    if target not in _ALLOWED_TRANSITIONS[bot.status]:
        raise InvalidTransitionError(f"Cannot transition {bot.bot_id} from {bot.status} to {target}")
    last_active = turn if target is BotStatus.ACTIVE else bot.last_active_turn
    return replace(bot, status=target, last_active_turn=last_active)
