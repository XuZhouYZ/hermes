import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from db.models import TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog

logger = logging.getLogger(__name__)


class DBWriter:
    """Unified write entry point for all DB persistence."""

    def __init__(self, session_factory: async_sessionmaker, ws_manager=None) -> None:
        self._sf = session_factory
        self._ws = ws_manager

    def set_ws_manager(self, ws_manager) -> None:
        self._ws = ws_manager

    async def _broadcast(self, msg_type: str, data: dict) -> None:
        if self._ws:
            await self._ws.broadcast({"type": msg_type, **data})

    async def save_task(self, task) -> None:
        async with self._sf() as session:
            existing = await session.get(TaskRecord, task.id)
            if existing:
                existing.status = (
                    task.status.value
                    if hasattr(task.status, "value")
                    else str(task.status)
                )
                existing.progress = task.progress
                existing.title = task.title
                existing.result = task.result
                existing.error_message = task.error_message
                if (
                    task.status.value
                    if hasattr(task.status, "value")
                    else str(task.status)
                ) == "completed":
                    existing.completed_at = datetime.now(timezone.utc)
            else:
                record = TaskRecord(
                    id=task.id,
                    title=task.title,
                    status=(
                        task.status.value
                        if hasattr(task.status, "value")
                        else str(task.status)
                    ),
                    priority=(
                        task.priority.value
                        if hasattr(task.priority, "value")
                        else str(task.priority)
                    ),
                    assigned_to=task.assigned_to,
                    parent_task_id=task.parent_task_id,
                    payload=(
                        json.dumps(task.payload)
                        if isinstance(task.payload, dict)
                        else str(task.payload or "{}")
                    ),
                    progress=task.progress,
                    result=task.result,
                    error_message=task.error_message,
                    created_at=task.created_at,
                    started_at=task.started_at,
                    completed_at=task.completed_at,
                    deadline=task.deadline,
                )
                session.add(record)
            await session.commit()

    async def update_task_status(
        self, task_id: str, status: str, progress: float = 0.0
    ) -> None:
        async with self._sf() as session:
            record = await session.get(TaskRecord, task_id)
            if record is None:
                return
            record.status = status
            record.progress = progress
            if status in ("completed", "failed"):
                record.completed_at = datetime.now(timezone.utc)
            if status == "in_progress" and record.started_at is None:
                record.started_at = datetime.now(timezone.utc)
            await session.commit()
        await self._broadcast("task_update", {
            "task_id": task_id, "status": status, "progress": progress,
        })

    async def save_pipeline_event(self, msg) -> None:
        async with self._sf() as session:
            event = PipelineEvent(
                parent_task_id=msg.payload.get("parent_task_id", ""),
                event_type=(
                    msg.event_type.value
                    if hasattr(msg.event_type, "value")
                    else str(msg.event_type)
                ),
                source=msg.source,
                target=msg.target,
                payload=json.dumps(msg.payload, default=str),
                timestamp=msg.timestamp or datetime.now(timezone.utc),
            )
            session.add(event)
            await session.commit()
        await self._broadcast("pipeline_event", {
            "parent_task_id": msg.payload.get("parent_task_id", ""),
            "event_type": msg.event_type.value if hasattr(msg.event_type, "value") else str(msg.event_type),
            "source": msg.source,
        })

    async def save_api_usage(
        self,
        provider: str,
        model_type: str,
        model_name: str,
        tokens_used: int = 0,
        success: bool = True,
        duration_ms: int = 0,
        error: str = "",
    ) -> None:
        async with self._sf() as session:
            log = ApiUsageLog(
                provider=provider,
                model_type=model_type,
                model_name=model_name,
                tokens_used=tokens_used,
                success=success,
                duration_ms=duration_ms,
                error_msg=error if error else None,
            )
            session.add(log)
            await session.commit()
        if not success:
            await self._broadcast("alert", {
                "alert_type": "api_failure",
                "message": f"{provider} {model_name} failed: {error}",
            })

    async def save_agent_snapshot(self, agents: list) -> None:
        async with self._sf() as session:
            for agent_info in agents:
                snap = AgentSnapshot(
                    agent_id=agent_info.id,
                    agent_name=agent_info.name,
                    role=(
                        agent_info.role.value
                        if hasattr(agent_info.role, "value")
                        else str(agent_info.role)
                    ),
                    status=(
                        agent_info.status.value
                        if hasattr(agent_info.status, "value")
                        else str(agent_info.status)
                    ),
                    current_task_id=agent_info.current_task_id,
                    capabilities=json.dumps(agent_info.capabilities),
                )
                session.add(snap)
            await session.commit()
        await self._broadcast("agent_status", {
            "agents": [
                {
                    "name": a.name,
                    "status": a.status.value if hasattr(a.status, "value") else str(a.status),
                }
                for a in agents
            ],
        })
