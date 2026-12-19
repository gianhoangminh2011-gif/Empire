"""Immutable allegiance records (empire, confidant, deathsworn)."""

from dataclasses import dataclass
from typing import Literal

OathKind = Literal["empire", "confidant", "deathsworn"]


@dataclass(frozen=True, slots=True)
class Allegiance:
    oath: OathKind = "empire"
    sworn_to_id: str | None = None
    bond_score: float = 50.0
    anti_interrogation: bool = False
