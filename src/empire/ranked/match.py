"""Symmetric ranked match config and Elo rating updates."""

from dataclasses import dataclass

from empire.core.resources import Resources
from empire.world.eras import EraName


@dataclass(frozen=True, slots=True)
class RankedMatchConfig:
    match_id: str
    seed: int
    starting_resources: Resources
    max_days: int
    starting_era: EraName = "ancient"
    allow_diplomacy: bool = False


@dataclass(frozen=True, slots=True)
class PlayerRating:
    player_id: str
    elo: float = 1200.0
    wins: int = 0
    losses: int = 0
    draws: int = 0


def update_elo(
    winner_rating: float,
    loser_rating: float,
    *,
    k_factor: float = 32.0,
    is_draw: bool = False,
) -> tuple[float, float]:
    expected_w = 1.0 / (1.0 + 10.0 ** ((loser_rating - winner_rating) / 400.0))
    expected_l = 1.0 - expected_w

    score_w = 0.5 if is_draw else 1.0
    score_l = 0.5 if is_draw else 0.0

    new_w = round(winner_rating + k_factor * (score_w - expected_w), 1)
    new_l = round(loser_rating + k_factor * (score_l - expected_l), 1)
    return new_w, new_l
