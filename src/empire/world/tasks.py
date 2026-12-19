"""Immutable task board with role checks and task dependencies."""

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Literal, Mapping

from empire.agents.roster import BotRecord

TaskStatus = Literal["pending", "assigned", "completed", "failed", "cancelled"]


def _empty_payload() -> Mapping[str, object]:
    return MappingProxyType({})


def _empty_tasks() -> Mapping[str, "Task"]:
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class Task:
    task_id: str
    required_role: str
    kind: str
    priority: int = 1
    remaining_ticks: int = 1
    dependencies: tuple[str, ...] = ()
    status: TaskStatus = "pending"
    assigned_bot_id: str | None = None
    payload: Mapping[str, object] = field(default_factory=_empty_payload)


@dataclass(frozen=True, slots=True)
class TaskBoard:
    _tasks: Mapping[str, Task] = field(default_factory=_empty_tasks)

    def get(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    def all_tasks(self) -> tuple[Task, ...]:
        return tuple(self._tasks.values())

    def submit(self, task: Task) -> "TaskBoard":
        if task.task_id in self._tasks:
            raise ValueError(f"task_id đã tồn tại: {task.task_id}")
        missing = [dep for dep in task.dependencies if dep not in self._tasks]
        if missing:
            raise ValueError(f"Thiếu task phụ thuộc: {missing}")
        if task.remaining_ticks < 1:
            raise ValueError("remaining_ticks phải >= 1.")

        new_map = dict(self._tasks)
        new_map[task.task_id] = task
        return TaskBoard(_tasks=MappingProxyType(new_map))

    def _deps_done(self, task: Task) -> bool:
        return all(self._tasks[dep].status == "completed" for dep in task.dependencies)

    def ready_tasks(self, role: str | None = None) -> tuple[Task, ...]:
        items = (
            task
            for task in self._tasks.values()
            if task.status == "pending"
            and self._deps_done(task)
            and (role is None or task.required_role == role)
        )
        return tuple(sorted(items, key=lambda t: (t.priority, t.task_id), reverse=True))

    def assign(self, task_id: str, bot: BotRecord) -> tuple["TaskBoard", BotRecord]:
        task = self._tasks.get(task_id)
        if task is None:
            raise KeyError(f"Không tìm thấy task: {task_id}")
        if task.status != "pending":
            raise ValueError(f"Task không ở trạng thái pending: {task.status}")
        if not self._deps_done(task):
            raise ValueError("Task phụ thuộc chưa hoàn thành.")
        if not bot.alive:
            raise ValueError("Bot đã tử trận, không thể nhận việc.")
        if bot.role != task.required_role:
            raise ValueError(f"Sai role: cần {task.required_role}, bot là {bot.role}.")
        if bot.current_task_id is not None:
            raise ValueError(f"Bot đang bận task {bot.current_task_id}.")

        new_task = replace(task, status="assigned", assigned_bot_id=bot.bot_id)
        new_bot = replace(bot, current_task_id=task.task_id)
        new_map = dict(self._tasks)
        new_map[task_id] = new_task
        return TaskBoard(_tasks=MappingProxyType(new_map)), new_bot

    def advance_task(self, task_id: str, bot: BotRecord) -> tuple["TaskBoard", BotRecord, bool]:
        """Advance assigned task by 1 tick; complete atomically when remaining_ticks hits 0."""
        task = self._tasks.get(task_id)
        if task is None or task.assigned_bot_id != bot.bot_id or task.status != "assigned":
            raise ValueError("Bot này không phải người đang giữ task hợp lệ.")

        left = task.remaining_ticks - 1
        new_map = dict(self._tasks)

        if left <= 0:
            new_map[task_id] = replace(task, remaining_ticks=0, status="completed")
            new_bot = replace(
                bot,
                current_task_id=None,
                completed_tasks=bot.completed_tasks + 1,
            )
            return TaskBoard(_tasks=MappingProxyType(new_map)), new_bot, True

        new_map[task_id] = replace(task, remaining_ticks=left)
        return TaskBoard(_tasks=MappingProxyType(new_map)), bot, False
