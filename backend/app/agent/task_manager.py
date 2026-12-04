"""
Task manager (spec sections 23-24, 60). Tracks task lifecycle, supports
cancellation, and keeps a step-by-step trace for the History UI.
"""
from __future__ import annotations

import enum
import time
import uuid
from dataclasses import dataclass, field
from typing import Any


class TaskStatus(str, enum.Enum):
    IDLE = "idle"
    PLANNING = "planning"
    RUNNING = "running"
    WAITING_FOR_CONFIRMATION = "waiting_for_confirmation"
    WAITING_FOR_USER = "waiting_for_user"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class TaskStep:
    description: str
    tool: str | None
    result: dict[str, Any] | None
    timestamp: float = field(default_factory=time.time)


@dataclass
class Task:
    task_id: str
    user_request: str
    status: TaskStatus = TaskStatus.IDLE
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)
    steps: list[TaskStep] = field(default_factory=list)
    final_result: str | None = None
    cancel_requested: bool = False

    def touch(self) -> None:
        self.updated_at = time.time()

    def add_step(self, description: str, tool: str | None = None, result: dict[str, Any] | None = None) -> None:
        self.steps.append(TaskStep(description=description, tool=tool, result=result))
        self.touch()


class TaskManager:
    def __init__(self):
        self._tasks: dict[str, Task] = {}
        self._current_task_id: str | None = None

    def create_task(self, user_request: str) -> Task:
        task = Task(task_id=str(uuid.uuid4()), user_request=user_request)
        self._tasks[task.task_id] = task
        self._current_task_id = task.task_id
        return task

    def get(self, task_id: str) -> Task | None:
        return self._tasks.get(task_id)

    def current(self) -> Task | None:
        if self._current_task_id is None:
            return None
        return self._tasks.get(self._current_task_id)

    def set_status(self, task_id: str, status: TaskStatus) -> None:
        task = self._tasks.get(task_id)
        if task:
            task.status = status
            task.touch()

    def request_cancel(self, task_id: str | None = None) -> bool:
        """Voice/UI 'stop' handler (spec section 39/60)."""
        tid = task_id or self._current_task_id
        task = self._tasks.get(tid) if tid else None
        if task is None or task.status not in (TaskStatus.RUNNING, TaskStatus.PLANNING, TaskStatus.WAITING_FOR_CONFIRMATION):
            return False
        task.cancel_requested = True
        task.status = TaskStatus.CANCELLED
        task.touch()
        return True

    def history(self) -> list[Task]:
        return sorted(self._tasks.values(), key=lambda t: t.created_at, reverse=True)
