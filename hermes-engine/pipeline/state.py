from __future__ import annotations
from enum import Enum
from datetime import datetime


class PipelineState(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

    def next(self) -> "PipelineState":
        transitions = {PipelineState.PENDING: PipelineState.RUNNING}
        if self.is_terminal:
            return self
        return transitions.get(self, PipelineState.RUNNING)

    @property
    def is_terminal(self) -> bool:
        return self in (PipelineState.COMPLETED, PipelineState.FAILED, PipelineState.CANCELLED)


class StageState(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

    def next(self) -> "StageState":
        transitions = {
            StageState.PENDING: StageState.IN_PROGRESS,
            StageState.IN_PROGRESS: StageState.COMPLETED,
        }
        if self.is_terminal:
            return self
        return transitions.get(self, StageState.IN_PROGRESS)

    @property
    def is_terminal(self) -> bool:
        return self in (StageState.COMPLETED, StageState.FAILED, StageState.SKIPPED)


class PipelineStatus:
    def __init__(self, pipeline_id: str, parent_task_id: str) -> None:
        self.pipeline_id = pipeline_id
        self.parent_task_id = parent_task_id
        self.state = PipelineState.PENDING
        self.stages: list[dict] = []
        self.overall_progress: float = 0.0
        self.started_at: datetime | None = None
        self.completed_at: datetime | None = None

    def add_stage(self, role: str, pipeline_order: int, subtask_id: str = "") -> None:
        self.stages.append({
            "role": role,
            "pipeline_order": pipeline_order,
            "subtask_id": subtask_id,
            "state": StageState.PENDING,
            "progress": 0.0,
            "retry_count": 0,
        })
        self.stages.sort(key=lambda s: s["pipeline_order"])

    def update_stage(self, role: str, *, state: StageState | None = None,
                     progress: float | None = None, retry_count: int | None = None) -> None:
        for stage in self.stages:
            if stage["role"] == role:
                if state is not None:
                    stage["state"] = state
                if progress is not None:
                    stage["progress"] = progress
                if retry_count is not None:
                    stage["retry_count"] = retry_count
                break
        self._recalc_progress()

    def _recalc_progress(self) -> None:
        if not self.stages:
            self.overall_progress = 0.0
            return
        total = sum(s["progress"] for s in self.stages)
        self.overall_progress = total / len(self.stages)