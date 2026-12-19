"""Immutable animal domestication and deathsworn conditioning mechanics."""

import random
from dataclasses import dataclass, replace
from typing import Literal

from empire.core.allegiance import Allegiance

AnimalKind = Literal["pack_ox", "messenger_bird", "warhorse", "war_elephant"]
ConditioningOutcome = Literal["pending", "sworn", "washed_out", "double_agent"]


@dataclass(frozen=True, slots=True)
class CompanionSpec:
    kind: AnimalKind
    taming_days: int
    food_upkeep_per_day: float
    speed_bonus: float = 0.0
    carry_bonus: int = 0
    report_delay_cut: int = 0
    siege_bonus: float = 0.0
    gunpowder_panic_risk: float = 0.0


@dataclass(frozen=True, slots=True)
class TamingJob:
    job_id: str
    spec: CompanionSpec
    trainer_id: str
    remaining_days: int
    progress_stability: float = 0.8


def tick_taming(
    job: TamingJob,
    *,
    food_supplied: bool,
) -> tuple[TamingJob, bool, str | None]:
    if not food_supplied:
        new_stab = max(0.0, job.progress_stability - 0.15)
        if new_stab <= 0.1:
            return replace(job, progress_stability=new_stab), False, (
                f"Thuần hóa {job.spec.kind} thất bại do bỏ đói!"
            )
        return replace(job, progress_stability=new_stab), False, None

    new_days = max(0, job.remaining_days - 1)
    if new_days == 0:
        return replace(job, remaining_days=0), True, f"Thuần hóa thành công {job.spec.kind}!"
    return replace(job, remaining_days=new_days), False, None


@dataclass(frozen=True, slots=True)
class DeathswornTrainingJob:
    job_id: str
    candidate_bot_id: str
    sponsor_id: str
    remaining_days: int
    origin_unrest: float
    from_captive: bool = False
    bond_score: float = 40.0
    food_supplied_all: bool = True


def resolve_deathsworn_conditioning(
    job: DeathswornTrainingJob,
    rng: random.Random,
) -> tuple[DeathswornTrainingJob, ConditioningOutcome, Allegiance | None, str]:
    if job.remaining_days > 0:
        return (
            replace(job, remaining_days=job.remaining_days - 1),
            "pending",
            None,
            f"Đang tôi luyện tử sĩ (còn {job.remaining_days - 1} ngày).",
        )

    success_chance = 0.35 + (job.bond_score / 100.0) * 0.45
    if not job.food_supplied_all:
        success_chance -= 0.25
    if job.from_captive:
        success_chance -= 0.15
    success_chance = max(0.10, min(0.90, success_chance))

    double_agent_chance = (job.origin_unrest / 100.0) * 0.25 + (0.15 if job.from_captive else 0.0)
    roll = rng.random()

    if roll < double_agent_chance:
        return (
            job,
            "double_agent",
            Allegiance(
                oath="deathsworn",
                sworn_to_id=job.sponsor_id,
                bond_score=0.0,
                anti_interrogation=False,
            ),
            "CẢNH BÁO NGẦM: Ứng viên ẩn chứa mầm phản bội!",
        )

    if roll < double_agent_chance + success_chance:
        return (
            job,
            "sworn",
            Allegiance(
                oath="deathsworn",
                sworn_to_id=job.sponsor_id,
                bond_score=100.0,
                anti_interrogation=True,
            ),
            "Tôi luyện thành công: đã xuất hiện một Tử sĩ trung thành tuyệt đối.",
        )

    return job, "washed_out", None, "Không đạt kiểm định ý chí — trả về vai trò cũ."
