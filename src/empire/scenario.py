"""Integrated 180-day headless campaign tying together v0.1-v0.3 modules."""

import random
from dataclasses import dataclass

from empire.agents.governor import Directive, DirectiveTier, OrderedDirective
from empire.agents.training import SkillState, TrainingJob, finalize_training
from empire.core.resources import Resources
from empire.ranked.match import update_elo
from empire.world.crises import (
    AssimilationState,
    RegionHealth,
    tick_assimilation,
    tick_famine_and_plague,
)
from empire.world.doctrines import Doctrine, DoctrineModifiers, compose_doctrines
from empire.world.domestication import CompanionSpec, TamingJob, tick_taming
from empire.world.economy import FiscalState, tick_fiscal
from empire.world.engine import AddDirectiveCommand, SpawnCommand, WorldState, step
from empire.world.eras import ERA_CONFIGS, TechSpec, validate_tech_spec
from empire.world.geography import SeaRoute, total_maritime_income
from empire.world.intrigue import (
    AllianceTreaty,
    AssassinationPlot,
    PowerState,
    resolve_assassination,
    tick_power_dynamics,
    tick_treaty,
)


@dataclass(frozen=True, slots=True)
class CampaignSummary:
    days: int
    seed: int
    final_resources: Resources
    alive_bots: int
    completed_directives: tuple[str, ...]
    fiscal: FiscalState
    region: RegionHealth
    assimilation: AssimilationState
    power: PowerState
    treaty: AllianceTreaty
    assassination_outcome: str
    skill_version: int
    taming_completed: bool
    active_modifiers: DoctrineModifiers
    elo_after_match: tuple[float, float]
    highlights: tuple[str, ...]


def run_integrated_campaign(days: int = 180, seed: int = 2027) -> CampaignSummary:
    rng = random.Random(seed)
    highlights: list[str] = []

    # 1. Tech ceiling check (strictly bans WMDs/modern super-weapons)
    validate_tech_spec(TechSpec("bronze_spear", "ancient", frozenset({"infantry"})))
    validate_tech_spec(TechSpec("siege_cannon", "early_modern", frozenset({"artillery"})))

    # 2. Initial world & schedule (v0.1)
    world_state = WorldState.new_game(seed=seed)
    schedule = {
        0: (
            SpawnCommand("g1", "gatherer"),
            SpawnCommand("g2", "gatherer"),
            SpawnCommand("gov1", "governor"),
            AddDirectiveCommand(
                OrderedDirective(
                    Directive("d_food", "gov1", "stockpile_resource", "food", 220, 5),
                    tier=DirectiveTier.CRITICAL,
                    order=1,
                )
            ),
            AddDirectiveCommand(
                OrderedDirective(
                    Directive("d_wood", "gov1", "stockpile_resource", "wood", 140, 3),
                    tier=DirectiveTier.HIGH,
                    order=1,
                    depends_on=("d_food",),
                )
            ),
        )
    }

    # 3. Geography + Maritime trade + Fiscal + Crises + Intrigue + Taming (v0.2 & v0.3)
    routes = (
        SeaRoute("sea_east", "capital_port", "trade_isle", base_trade_value=12.0),
        SeaRoute("sea_north", "capital_port", "iron_port", base_trade_value=8.0),
    )
    fiscal = FiscalState(gold=float(world_state.resources.gold), tax_rate=0.22)
    region = RegionHealth("capital_valley", population=120, carrying_capacity=140)
    assimilation = AssimilationState(
        doctrine_id="doc_steppe",
        origin_faction="steppe_khanate",
        remaining_days=30,
        unrest=20.0,
        garrison_soldiers=6,
        governor_skill_level=2,
    )
    power = PowerState("gov1", ambition=25.0, loyalty=75.0, provinces_held=2, subordinates=2)
    treaty = AllianceTreaty("ally_01", "defensive", frozenset({"player", "river_republic"}))

    taming_job = TamingJob(
        "tame_birds",
        CompanionSpec("messenger_bird", taming_days=14, food_upkeep_per_day=0.2, report_delay_cut=2),
        trainer_id="g1",
        remaining_days=14,
    )
    taming_completed = False

    # Integrated day-by-day simulation loop (1 tick = 1 game day)
    for day in range(1, days + 1):
        cmds = schedule.get(world_state.tick, ())
        world_state, _ = step(world_state, cmds)
        food_ok = world_state.resources.food > 0

        trade_income = total_maritime_income(routes, merchant_count=1)
        fiscal, fiscal_unrest, f_note = tick_fiscal(
            fiscal,
            taxable_population=region.population,
            trade_income=trade_income,
            military_upkeep_gold=18.0,
            debase_coin=(day == 90 and fiscal.gold < 40.0),
        )
        if f_note:
            highlights.append(f"Ngày {day}: {f_note}")

        region, health_unrest, h_events = tick_famine_and_plague(
            region,
            food_available=food_ok,
            trade_from_infected=(day in (60, 120)),
            rng_roll=rng.random(),
        )
        for ev in h_events:
            highlights.append(f"Ngày {day}: {ev}")

        if assimilation.remaining_days > 0 and assimilation.status != "rebellion":
            assimilation, a_note = tick_assimilation(
                assimilation,
                overextension_count=1,
                diplomat_pacify=0.5,
            )
            if a_note:
                highlights.append(f"Ngày {day}: {a_note}")

        power, p_note = tick_power_dynamics(
            power,
            won_major_battle=(day == 45),
            rewarded=(day == 60),
            bribe_pressure=0.2 if (fiscal_unrest + health_unrest) > 2.0 else 0.0,
        )
        if p_note:
            highlights.append(f"Ngày {day}: {p_note}")

        if day == 100:
            treaty, t_note = tick_treaty(treaty, current_day=day, helped_in_war=True)
            if t_note:
                highlights.append(f"Ngày {day}: {t_note}")

        if not taming_completed:
            taming_job, done, tame_note = tick_taming(taming_job, food_supplied=food_ok)
            if done:
                taming_completed = True
                if tame_note:
                    highlights.append(f"Ngày {day}: {tame_note}")

    # 4. Assassination plot check with deterministic RNG
    plot = AssassinationPlot(
        plot_id="plot_01",
        plotter_faction="rival_empire",
        target_bot_id="gov1",
        remaining_days=0,
        agent_skill=0.55,
        gold_spent=150,
        target_security=0.5,
        target_local_unrest=assimilation.unrest,
        target_confidants=1,
        use_deathsworn=True,
    )
    assassination = resolve_assassination(plot, rng)
    highlights.append(f"Âm mưu {plot.plot_id}: {assassination.note}")

    # 5. Doctrines fusion + AI skill training + Ranked Elo
    doctrines = (
        Doctrine(
            "doc_river", "river_republic", "ancient", "Khai khẩn châu thổ",
            DoctrineModifiers(supply_efficiency=1.25), assimilate_days=15, slot_cost=1,
        ),
        Doctrine(
            "doc_steppe", "steppe_khanate", "ancient", "Phục kích thảo nguyên",
            DoctrineModifiers(ambush_bonus=1.4), assimilate_days=30, slot_cost=1,
        ),
    )
    active_modifiers = compose_doctrines(
        doctrines, max_slots=ERA_CONFIGS[world_state.era].max_doctrine_slots
    )

    skill, ok, skill_msg = finalize_training(
        TrainingJob("g1", "gathering", target_version=2, remaining_ticks=0, samples_used=24, required_samples=15, min_eval_score=0.75),
        SkillState("gathering", version=1, eval_score=0.60),
        eval_score=0.83,
    )
    highlights.append(skill_msg)
    assert ok

    elo_after = update_elo(1200.0, 1200.0)

    return CampaignSummary(
        days=days,
        seed=seed,
        final_resources=world_state.resources,
        alive_bots=world_state.roster.alive_count,
        completed_directives=tuple(sorted(world_state.completed_directives)),
        fiscal=fiscal,
        region=region,
        assimilation=assimilation,
        power=power,
        treaty=treaty,
        assassination_outcome=assassination.outcome,
        skill_version=skill.version,
        taming_completed=taming_completed,
        active_modifiers=active_modifiers,
        elo_after_match=elo_after,
        highlights=tuple(highlights),
    )
