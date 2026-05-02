from enum import Enum
from uuid import uuid4

from pydantic import BaseModel


class AgentRole(str, Enum):
    HERMES = "hermes"
    CEO = "ceo"
    SCRIPT_WRITER = "script_writer"
    CREATIVE = "creative"
    DESIGNER = "designer"
    VOICE = "voice"
    EDITOR = "editor"
    PUBLISHER = "publisher"
    DATA_ANALYST = "data_analyst"
    PROJECT_MANAGER = "project_manager"
    DEVELOPER = "developer"
    GENERALIST = "generalist"


class AgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    BLOCKED = "blocked"
    OFFLINE = "offline"


class AgentInfo(BaseModel):
    id: str = ""
    name: str
    role: AgentRole
    status: AgentStatus = AgentStatus.IDLE
    capabilities: list[str] = []
    current_task_id: str | None = None

    def __init__(self, **data):
        if "id" not in data or not data["id"]:
            data["id"] = str(uuid4())
        super().__init__(**data)