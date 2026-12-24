"""Validated command definitions for EMPIRE: AGE OF LEGACY."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Union


class CommandError(ValueError):
    """Raised when a command fails validation; state must remain untouched."""


@dataclass(frozen=True, slots=True)
class BuildBuildingCommand:
    empire_id: str
    settlement_id: str
    building_id: str


@dataclass(frozen=True, slots=True)
class SetTaxRateCommand:
    empire_id: str
    tax_rate: int


@dataclass(frozen=True, slots=True)
class SetResearchCommand:
    empire_id: str
    technology_id: str


@dataclass(frozen=True, slots=True)
class EndTurnCommand:
    pass


Command = Union[
    BuildBuildingCommand,
    SetTaxRateCommand,
    SetResearchCommand,
    EndTurnCommand,
]
