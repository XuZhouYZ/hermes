from datetime import datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel


class EventType(str, Enum):
    HERMES_COMMAND = "hermes:command"
    HERMES_TASK_CREATE = "hermes:task_create"
    HERMES_URGE = "hermes:urge"
    CEO_PLAN = "ceo:plan"
    CEO_PROGRESS = "ceo:progress"
    TASK_ASSIGN = "task:assign"
    TASK_PROGRESS = "task:progress"
    TASK_COMPLETE = "task:complete"
    TASK_BLOCKED = "task:blocked"
    TASK_TIMEOUT = "task:timeout"
    BUS_BROADCAST = "bus:broadcast"
    # Pipeline events
    PIPELINE_START = "pipeline:start"
    PIPELINE_STATUS = "pipeline:status"
    PIPELINE_COMPLETE = "pipeline:complete"
    SUBTASK_HEARTBEAT = "subtask:heartbeat"
    SUBTASK_FAILED = "subtask:failed"
    RUNNER_URGE = "runner:urge"
    RUNNER_RETRY = "runner:retry"
    RUNNER_ESCALATE = "runner:escalate"
    CEO_OVERRIDE = "ceo:override"
    RESULT_NOTIFY = "result:notify"


class Message(BaseModel):
    id: str = ""
    event_type: EventType
    source: str
    target: str
    payload: dict = {}
    timestamp: datetime | None = None

    def __init__(self, **data):
        if "id" not in data or not data["id"]:
            data["id"] = str(uuid4())
        if "timestamp" not in data or data.get("timestamp") is None:
            data["timestamp"] = datetime.utcnow()
        super().__init__(**data)