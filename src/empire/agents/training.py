"""Immutable AI-style skill training and validation gate."""

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class TrainingJob:
    bot_id: str
    skill_name: str
    target_version: int
    remaining_ticks: int
    samples_used: int
    required_samples: int
    min_eval_score: float


@dataclass(frozen=True, slots=True)
class SkillState:
    skill_name: str
    version: int
    eval_score: float


def finalize_training(
    job: TrainingJob,
    current_skill: SkillState,
    eval_score: float,
) -> tuple[SkillState, bool, str]:
    if job.remaining_ticks > 0:
        return current_skill, False, f"Chưa train xong (còn {job.remaining_ticks} ngày)."
    if job.samples_used < job.required_samples:
        return (
            current_skill,
            False,
            f"Thiếu dữ liệu ({job.samples_used}/{job.required_samples}).",
        )
    if eval_score < job.min_eval_score:
        return (
            current_skill,
            False,
            (
                f"Trượt kiểm định ({eval_score:.2f} < {job.min_eval_score:.2f}) — "
                f"giữ nguyên bản v{current_skill.version}."
            ),
        )

    upgraded = replace(
        current_skill,
        version=job.target_version,
        eval_score=eval_score,
    )
    return upgraded, True, f"Đạt kiểm định! Nâng {job.skill_name} lên v{upgraded.version}."
