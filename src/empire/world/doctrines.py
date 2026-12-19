"""Immutable national doctrines and composable empire modifiers."""

from dataclasses import dataclass

from empire.world.eras import EraName


@dataclass(frozen=True, slots=True)
class DoctrineModifiers:
    ambush_bonus: float = 1.0
    fort_defense: float = 1.0
    supply_efficiency: float = 1.0
    diplomacy_power: float = 1.0
    research_speed: float = 1.0
    artillery_pierce: float = 0.0
    training_speed: float = 1.0


@dataclass(frozen=True, slots=True)
class Doctrine:
    doctrine_id: str
    origin_faction: str
    era: EraName
    name: str
    modifiers: DoctrineModifiers
    assimilate_days: int
    slot_cost: int = 1


def compose_doctrines(
    active: tuple[Doctrine, ...],
    max_slots: int,
) -> DoctrineModifiers:
    if sum(d.slot_cost for d in active) > max_slots:
        raise ValueError("Vượt quá số ô dung hợp học thuyết của đế chế!")

    ambush = fort = supply = diplo = research = train = 1.0
    pierce = 0.0

    for d in active:
        m = d.modifiers
        ambush *= m.ambush_bonus
        fort *= m.fort_defense
        supply *= m.supply_efficiency
        diplo *= m.diplomacy_power
        research *= m.research_speed
        train *= m.training_speed
        pierce = min(0.95, pierce + m.artillery_pierce)

    return DoctrineModifiers(
        ambush_bonus=round(ambush, 3),
        fort_defense=round(fort, 3),
        supply_efficiency=round(supply, 3),
        diplomacy_power=round(diplo, 3),
        research_speed=round(research, 3),
        artillery_pierce=round(pierce, 3),
        training_speed=round(train, 3),
    )
