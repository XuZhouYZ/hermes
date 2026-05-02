from datetime import datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, model_validator


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    BLOCKED = "blocked"
    FAILED = "failed"


class TaskPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Task(BaseModel):
    model_config = ConfigDict(validate_assignment=True)

    id: str = ""
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    progress: float = 0.0
    payload: dict = {}
    assigned_to: str | None = None
    parent_task_id: str | None = None
    deadline: datetime | None = None
    result: str | None = None
    error_message: str | None = None
    created_at: datetime | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None

    def __init__(self, **data):
        if "id" not in data or not data["id"]:
            data["id"] = str(uuid4())
        if "created_at" not in data or data.get("created_at") is None:
            data["created_at"] = datetime.utcnow()
        super().__init__(**data)

    @model_validator(mode="after")
    def _set_completed_at(self) -> "Task":
        if self.status == TaskStatus.COMPLETED and self.completed_at is None:
            object.__setattr__(self, "completed_at", datetime.utcnow())
        return self