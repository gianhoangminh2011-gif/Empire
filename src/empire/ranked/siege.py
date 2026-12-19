"""Deterministic siege combat (attack/defend fortress) and symmetric Ranked duel runner."""

from dataclasses import dataclass, replace

from empire.ranked.match import RankedMatchConfig, update_elo
from empire.world.doctrines import DoctrineModifiers
from empire.world.eras import ERA_CONFIGS, EraName
from empire.world.geography import TERRAINS, TerrainKind


@dataclass(frozen=True, slots=True)
class SiegeArmy:
    faction: str
    soldiers: int
    supply_ok: bool = True
    commander_alive: bool = True
    artillery_power: float = 0.0
    deathsworn_saboteurs: int = 0
    modifiers: DoctrineModifiers = DoctrineModifiers()


@dataclass(frozen=True, slots=True)
class FortressState:
    faction: str
    wall_hp: float
    max_wall_hp: float
    garrison: int
    terrain: TerrainKind = "mountain_pass"
    supply_ok: bool = True
    commander_alive: bool = True
    confidants: int = 0
    modifiers: DoctrineModifiers = DoctrineModifiers()


@dataclass(frozen=True, slots=True)
class SiegeDayResult:
    day: int
    attacker: SiegeArmy
    defender: FortressState
    winner: str | None
    note: str


def resolve_siege_day(
    day: int,
    era: EraName,
    attacker: SiegeArmy,
    defender: FortressState,
) -> SiegeDayResult:
    era_cfg = ERA_CONFIGS[era]
    terrain_cfg = TERRAINS[defender.terrain]

    # 1. Effective wall defense (reduced by artillery armor pierce in Early Modern era)
    raw_fort_mult = era_cfg.fort_defense_multiplier * terrain_cfg.fort_bonus * defender.modifiers.fort_defense
    pierce = min(0.95, era_cfg.artillery_armor_pierce + attacker.modifiers.artillery_pierce)
    wall_factor = 1.0 if defender.wall_hp <= 0 else max(1.0, raw_fort_mult * (1.0 - pierce))

    # 2. Sabotage from Deathsworn (bypassed partially by defender confidants)
    used_saboteurs = attacker.deathsworn_saboteurs
    wall_damage = attacker.artillery_power * (1.0 + pierce)
    if used_saboteurs > 0:
        blocked = min(used_saboteurs, defender.confidants)
        effective_sabs = max(0, used_saboteurs - blocked)
        wall_damage += effective_sabs * 18.0
        attacker = replace(attacker, deathsworn_saboteurs=0)

    new_wall_hp = max(0.0, defender.wall_hp - wall_damage)

    # 3. Combat power factoring supply cuts & commander morale
    atk_morale = 1.0 if attacker.commander_alive else (1.0 - era_cfg.commander_loss_morale_drop)
    def_morale = 1.0 if defender.commander_alive else (1.0 - era_cfg.commander_loss_morale_drop)

    atk_power = attacker.soldiers * atk_morale * (1.0 if attacker.supply_ok else 0.65)
    def_power = defender.garrison * def_morale * wall_factor * (1.0 if defender.supply_ok else 0.65)

    # Daily attrition from fighting + supply cut
    atk_loss = max(1, round((def_power / max(1.0, atk_power)) * 2.5))
    def_loss = max(1, round((atk_power / max(1.0, def_power)) * 2.5))
    if not attacker.supply_ok:
        atk_loss += max(1, round(attacker.soldiers * era_cfg.supply_cut_attrition * 0.2))
    if not defender.supply_ok:
        def_loss += max(1, round(defender.garrison * era_cfg.supply_cut_attrition * 0.2))

    new_atk = replace(attacker, soldiers=max(0, attacker.soldiers - atk_loss))
    new_def = replace(
        defender,
        wall_hp=round(new_wall_hp, 1),
        garrison=max(0, defender.garrison - def_loss),
    )

    if new_def.garrison == 0:
        return SiegeDayResult(day, new_atk, new_def, attacker.faction, f"Thành sụp đổ ở ngày {day}!")
    if new_atk.soldiers == 0:
        return SiegeDayResult(day, new_atk, new_def, defender.faction, f"Phòng thủ thắng ở ngày {day}!")

    return SiegeDayResult(
        day,
        new_atk,
        new_def,
        None,
        f"Ngày {day}: công còn {new_atk.soldiers}, thủ còn {new_def.garrison} (tường {new_def.wall_hp}).",
    )


@dataclass(frozen=True, slots=True)
class RankedDuelSummary:
    match_id: str
    winner: str | None
    days_elapsed: int
    new_ratings: tuple[float, float]
    final_attacker_soldiers: int
    final_defender_garrison: int
    final_wall_hp: float


def run_ranked_siege_duel(
    config: RankedMatchConfig,
    attacker: SiegeArmy,
    defender: FortressState,
    *,
    attacker_elo: float = 1200.0,
    defender_elo: float = 1200.0,
) -> RankedDuelSummary:
    atk, dfn = attacker, defender
    winner: str | None = None
    day = 0

    for day in range(1, config.max_days + 1):
        res = resolve_siege_day(day, config.starting_era, atk, dfn)
        atk, dfn, winner = res.attacker, res.defender, res.winner
        if winner is not None:
            break

    if winner == attacker.faction:
        new_atk_elo, new_def_elo = update_elo(attacker_elo, defender_elo)
        ratings = (new_atk_elo, new_def_elo)
    elif winner == defender.faction:
        new_def_elo, new_atk_elo = update_elo(defender_elo, attacker_elo)
        ratings = (new_atk_elo, new_def_elo)
    else:
        ratings = update_elo(attacker_elo, defender_elo, is_draw=True)

    return RankedDuelSummary(
        match_id=config.match_id,
        winner=winner,
        days_elapsed=day,
        new_ratings=ratings,
        final_attacker_soldiers=atk.soldiers,
        final_defender_garrison=dfn.garrison,
        final_wall_hp=dfn.wall_hp,
    )
