"""Hierarchical directive planning for Governor bots (with anti-famine standing order)."""

from dataclasses import dataclass
from enum import IntEnum
from types import MappingProxyType
from typing import Literal

from empire.agents.roster import BotRoster
from empire.core.resources import Resources
from empire.world.tasks import Task, TaskBoard

DirectiveKind = Literal["stockpile_resource", "maintain_food_floor"]


class DirectiveTier(IntEnum):
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4


@dataclass(frozen=True, slots=True)
class Directive:
    directive_id: str
    governor_id: str
    kind: DirectiveKind
    target_key: str
    target_amount: int
    priority: int = 3
    deadline_tick: int | None = None


@dataclass(frozen=True, slots=True)
class OrderedDirective:
    directive: Directive
    tier: DirectiveTier
    order: int
    depends_on: tuple[str, ...] = ()

    @property
    def sort_key(self) -> tuple[int, int]:
        return (int(self.tier), self.order)


@dataclass(frozen=True, slots=True)
class GovernorPlan:
    directive_id: str
    new_tasks: tuple[Task, ...]
    status: Literal["planned", "in_progress", "achieved", "blocked"]
    note: str = ""


def _active_tasks_for_directive(board: TaskBoard, directive_id: str) -> int:
    return sum(
        1
        for task in board.all_tasks()
        if task.status in ("pending", "assigned")
        and task.payload.get("directive_id") == directive_id
    )


def plan_governor_directive(
    directive: Directive,
    tick: int,
    inventory: Resources,
    roster: BotRoster,
    board: TaskBoard,
) -> GovernorPlan:
    if directive.kind not in ("stockpile_resource", "maintain_food_floor"):
        return GovernorPlan(directive.directive_id, (), "blocked", f"Chưa hỗ trợ: {directive.kind}")

    current = getattr(inventory, directive.target_key, None)
    if current is None:
        return GovernorPlan(
            directive.directive_id, (), "blocked", f"Tài nguyên không hợp lệ: {directive.target_key}"
        )

    deficit = directive.target_amount - current
    if deficit <= 0:
        if directive.kind == "maintain_food_floor":
            # Standing order stays active silently when above floor
            return GovernorPlan(directive.directive_id, (), "in_progress", "Đang giữ an toàn mức lương thực.")
        return GovernorPlan(directive.directive_id, (), "achieved", "Đã đạt chỉ tiêu kho.")

    if _active_tasks_for_directive(board, directive.directive_id) > 0:
        return GovernorPlan(
            directive.directive_id, (), "in_progress", f"Đang thực thi (thiếu {deficit})."
        )

    idle_gatherers = roster.idle_by_role("gatherer")
    if not idle_gatherers:
        return GovernorPlan(
            directive.directive_id,
            (),
            "blocked",
            "Không có gatherer rảnh để thực hiện chỉ thị.",
        )

    chunk = min(20, max(5, (deficit + len(idle_gatherers) - 1) // len(idle_gatherers)))
    tasks = tuple(
        Task(
            task_id=f"{directive.directive_id}_t{tick}_{idx}",
            required_role="gatherer",
            kind=f"gather_{directive.target_key}",
            priority=directive.priority,
            remaining_ticks=2,
            payload=MappingProxyType(
                {
                    "resource": directive.target_key,
                    "amount": chunk,
                    "directive_id": directive.directive_id,
                }
            ),
        )
        for idx in range(len(idle_gatherers))
    )
    return GovernorPlan(
        directive.directive_id,
        tasks,
        "planned",
        f"Thiếu {deficit} {directive.target_key} — giao {len(tasks)} task.",
    )


def run_governor_queue(
    queue: tuple[OrderedDirective, ...],
    completed_ids: frozenset[str],
    tick: int,
    inventory: Resources,
    roster: BotRoster,
    board: TaskBoard,
    *,
    strict_tier_lock: bool = True,
) -> tuple[GovernorPlan, ...]:
    ordered = sorted(queue, key=lambda item: item.sort_key)
    plans: list[GovernorPlan] = []
    highest_active_tier: DirectiveTier | None = None

    for item in ordered:
        d = item.directive
        if d.directive_id in completed_ids:
            continue

        waiting_for = [dep for dep in item.depends_on if dep not in completed_ids]
        if waiting_for:
            plans.append(
                GovernorPlan(
                    d.directive_id, (), "blocked", f"Chờ lệnh tiên quyết: {', '.join(waiting_for)}"
                )
            )
            continue

        if strict_tier_lock and highest_active_tier is not None and item.tier > highest_active_tier:
            plans.append(
                GovernorPlan(
                    d.directive_id,
                    (),
                    "blocked",
                    f"Tạm giữ do còn lệnh cấp {highest_active_tier.name} chưa xong.",
                )
            )
            continue

        plan = plan_governor_directive(d, tick, inventory, roster, board)
        plans.append(plan)

        # Only lock lower tiers if this directive actually needs work right now
        needs_lock = plan.status == "planned" or (
            plan.status in ("in_progress", "blocked") and d.kind != "maintain_food_floor"
        )
        if needs_lock and highest_active_tier is None:
            highest_active_tier = item.tier

    return tuple(plans)
