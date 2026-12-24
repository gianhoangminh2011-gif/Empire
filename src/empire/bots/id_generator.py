"""Deterministic, campaign-persistent bot ID generator backed by `WorldState.next_bot_seq`."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from empire.world.engine import WorldState


def format_bot_id(tick: int, seq: int) -> str:
    """Format a canonical deterministic bot identifier `bot_{tick}_{seq:06d}`."""
    if isinstance(tick, bool) or not isinstance(tick, int) or tick < 0:
        raise ValueError(f"tick must be a non-negative int, got {tick!r}")
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 0:
        raise ValueError(f"seq must be a non-negative int, got {seq!r}")
    return f"bot_{tick}_{seq:06d}"


def next_bot_id(state: WorldState) -> tuple[str, WorldState]:
    """Allocate the next unique bot ID and return `(bot_id, updated_state)`."""
    seq = state.next_bot_seq
    bot_id = format_bot_id(state.tick, seq)
    return bot_id, replace(state, next_bot_seq=seq + 1)
