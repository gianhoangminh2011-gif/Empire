"""Pure deterministic simulation engine for EAL-FOUNDATION-001."""

from __future__ import annotations

from dataclasses import replace

from eal.commands import (
    BuildBuildingCommand,
    Command,
    CommandError,
    EndTurnCommand,
    SetResearchCommand,
    SetTaxRateCommand,
)
from eal.models import (
    BUILDING_COSTS,
    BUILDING_OUTPUT,
    Empire,
    GameState,
    HistoricalEvent,
    ResourceStock,
    Settlement,
)
from eal.rng import RandomStreams


def create_initial_state(seed: int = 12345) -> GameState:
    """Create the initial Aethra MVP scenario with 3 factions (1 player + 2 AI)."""
    empires = (
        Empire(
            empire_id="auralis",
            name="Auralis",
            faction_id="auralis",
            resources=ResourceStock(food=120, wood=100, stone=60, iron=30, gold=100, knowledge=10),
            government="council",
            tax_rate=15,
            active_research="basic_agriculture",
            settlement_ids=("s_auralis_1",),
        ),
        Empire(
            empire_id="varkhan",
            name="Varkhan",
            faction_id="varkhan",
            resources=ResourceStock(food=110, wood=120, stone=80, iron=50, gold=90, knowledge=5),
            government="monarchy",
            tax_rate=20,
            active_research="stone_masonry",
            settlement_ids=("s_varkhan_1",),
        ),
        Empire(
            empire_id="elyndor",
            name="Elyndor",
            faction_id="elyndor",
            resources=ResourceStock(food=115, wood=95, stone=55, iron=30, gold=140, knowledge=8),
            government="republic",
            tax_rate=12,
            active_research="trade_ledgers",
            settlement_ids=("s_elyndor_1",),
        ),
    )
    settlements = (
        Settlement("s_auralis_1", "auralis", "Aurelia", population=24, housing_capacity=50, satisfaction=78, buildings=("farm", "housing", "lumber_camp")),
        Settlement("s_varkhan_1", "varkhan", "Kharak", population=26, housing_capacity=50, satisfaction=74, buildings=("farm", "housing", "quarry")),
        Settlement("s_elyndor_1", "elyndor", "Solmere", population=22, housing_capacity=50, satisfaction=80, buildings=("farm", "housing", "market")),
    )
    history = (
        HistoricalEvent(turn=0, event_type="foundation", entity_id="auralis", summary="Auralis established Aurelia."),
        HistoricalEvent(turn=0, event_type="foundation", entity_id="varkhan", summary="Varkhan established Kharak."),
        HistoricalEvent(turn=0, event_type="foundation", entity_id="elyndor", summary="Elyndor established Solmere."),
    )
    state = GameState(schema_version=1, seed=seed, turn=0, empires=empires, settlements=settlements, history=history)
    validate_state(state)
    return state


def validate_state(state: GameState) -> None:
    """Assert core simulation invariants."""
    if state.turn < 0:
        raise ValueError("turn must be non-negative")
    emp_ids = {e.empire_id for e in state.empires}
    if len(emp_ids) != len(state.empires):
        raise ValueError("duplicate empire_id detected")
    set_ids = {s.settlement_id for s in state.settlements}
    if len(set_ids) != len(state.settlements):
        raise ValueError("duplicate settlement_id detected")
    for s in state.settlements:
        if s.owner_id not in emp_ids:
            raise ValueError(f"settlement {s.settlement_id} has unknown owner {s.owner_id}")


def apply_command(state: GameState, cmd: Command) -> GameState:
    """Validate and apply a single command immutably without mutating invalid state."""
    if isinstance(cmd, EndTurnCommand):
        return resolve_turn(state)

    if isinstance(cmd, BuildBuildingCommand):
        if cmd.building_id not in BUILDING_COSTS:
            raise CommandError(f"Unknown building: {cmd.building_id}")
        emp_idx = next((i for i, e in enumerate(state.empires) if e.empire_id == cmd.empire_id), None)
        set_idx = next((i for i, s in enumerate(state.settlements) if s.settlement_id == cmd.settlement_id), None)
        if emp_idx is None:
            raise CommandError(f"Unknown empire: {cmd.empire_id}")
        if set_idx is None:
            raise CommandError(f"Unknown settlement: {cmd.settlement_id}")
        emp = state.empires[emp_idx]
        st = state.settlements[set_idx]
        if st.owner_id != emp.empire_id:
            raise CommandError(f"Empire {emp.empire_id} does not own {st.settlement_id}")
        cost = BUILDING_COSTS[cmd.building_id]
        if not emp.resources.can_afford(cost):
            raise CommandError(f"Insufficient resources for {cmd.building_id}")

        new_emp = replace(emp, resources=emp.resources.spend(cost))
        new_cap = st.housing_capacity + (25 if cmd.building_id == "housing" else 0)
        new_st = replace(st, buildings=st.buildings + (cmd.building_id,), housing_capacity=new_cap)

        empires = list(state.empires)
        empires[emp_idx] = new_emp
        settlements = list(state.settlements)
        settlements[set_idx] = new_st
        history = state.history + (
            HistoricalEvent(
                turn=state.turn,
                event_type="construction",
                entity_id=st.settlement_id,
                summary=f"{emp.name} built {cmd.building_id} in {st.name}.",
            ),
        )
        return replace(state, empires=tuple(empires), settlements=tuple(settlements), history=history)

    if isinstance(cmd, SetTaxRateCommand):
        if not (0 <= cmd.tax_rate <= 60):
            raise CommandError("tax_rate must be within [0, 60]")
        emp_idx = next((i for i, e in enumerate(state.empires) if e.empire_id == cmd.empire_id), None)
        if emp_idx is None:
            raise CommandError(f"Unknown empire: {cmd.empire_id}")
        empires = list(state.empires)
        empires[emp_idx] = replace(empires[emp_idx], tax_rate=cmd.tax_rate)
        return replace(state, empires=tuple(empires))

    if isinstance(cmd, SetResearchCommand):
        if not cmd.technology_id.strip():
            raise CommandError("technology_id must be non-empty")
        emp_idx = next((i for i, e in enumerate(state.empires) if e.empire_id == cmd.empire_id), None)
        if emp_idx is None:
            raise CommandError(f"Unknown empire: {cmd.empire_id}")
        empires = list(state.empires)
        empires[emp_idx] = replace(empires[emp_idx], active_research=cmd.technology_id)
        return replace(state, empires=tuple(empires))

    raise CommandError(f"Unsupported command: {cmd!r}")


def _compute_satisfaction(food_sec: int, housing: int, edu: int, emp: int, gov: int) -> int:
    """S = 0.30F + 0.25H + 0.20E + 0.15J + 0.10G (integer-rounded to [0, 100])."""
    score = (30 * food_sec + 25 * housing + 20 * edu + 15 * emp + 10 * gov) // 100
    return max(0, min(100, score))


def resolve_turn(state: GameState) -> GameState:
    """Execute one deterministic turn update across economy, population, and legacy."""
    streams = RandomStreams(state.seed)
    econ_rng = streams.stream("economy", state.economy_rng_step)
    next_turn = state.turn + 1

    new_empires: list[Empire] = []
    new_settlements: list[Settlement] = list(state.settlements)
    new_history: list[HistoricalEvent] = list(state.history)

    for emp in state.empires:
        prod = ResourceStock()
        cons_food = 0
        owned_indices = [i for i, s in enumerate(new_settlements) if s.owner_id == emp.empire_id]
        total_pop = 0
        for idx in owned_indices:
            st = new_settlements[idx]
            total_pop += st.population
            for b_id in st.buildings:
                prod = prod.add(BUILDING_OUTPUT.get(b_id, ResourceStock()))
            # Deterministic harvest variation in [-1, +1] food
            harvest_bonus = econ_rng.randint(-1, 1)
            prod = prod.add(ResourceStock(food=max(0, 1 + harvest_bonus)))
            cons_food += max(1, st.population // 3)

        # Tax revenue scales with population and tax_rate
        tax_gold = (total_pop * emp.tax_rate) // 25
        prod = prod.add(ResourceStock(gold=tax_gold))
        cons = ResourceStock(food=cons_food)

        nxt_res, shortages = emp.resources.apply_net(prod, cons)
        new_empires.append(replace(emp, resources=nxt_res))

        if "food" in shortages:
            new_history.append(
                HistoricalEvent(
                    turn=next_turn,
                    event_type="shortage",
                    entity_id=emp.empire_id,
                    summary=f"{emp.name} suffered a food shortage.",
                )
            )

        # Update population & satisfaction for each owned settlement
        food_sec = 30 if "food" in shortages else 85
        gov_score = max(20, 100 - emp.tax_rate)
        for idx in owned_indices:
            st = new_settlements[idx]
            housing_score = 100 if st.population <= st.housing_capacity else max(20, (st.housing_capacity * 100) // max(1, st.population))
            edu_score = 80 if "academy" in st.buildings else 45
            emp_score = 80
            sat = _compute_satisfaction(food_sec, housing_score, edu_score, emp_score, gov_score)

            if "food" in shortages:
                delta_pop = -1
            elif sat >= 70 and st.population < st.housing_capacity:
                delta_pop = 1
            else:
                delta_pop = 0
            nxt_pop = max(1, st.population + delta_pop)
            new_settlements[idx] = replace(st, population=nxt_pop, satisfaction=sat)

    nxt_state = replace(
        state,
        turn=next_turn,
        empires=tuple(new_empires),
        settlements=tuple(new_settlements),
        history=tuple(new_history),
        economy_rng_step=state.economy_rng_step + 1,
    )
    validate_state(nxt_state)
    return nxt_state


def simulate(
    initial_state: GameState,
    commands: tuple[Command, ...] = (),
    *,
    turns: int = 0,
) -> GameState:
    """Apply a command sequence, then advance `turns` additional deterministic turns."""
    state = initial_state
    for cmd in commands:
        state = apply_command(state, cmd)
    for _ in range(turns):
        state = resolve_turn(state)
    return state
