from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, String, Text, Integer, Float, Boolean, DateTime, Index
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid4())


class TaskRecord(Base):
    __tablename__ = "task_records"

    id = Column(String, primary_key=True, default=_uuid)
    title = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")
    priority = Column(String, nullable=False, default="normal")
    assigned_to = Column(String, nullable=True)
    parent_task_id = Column(String, nullable=True)
    payload = Column(Text, nullable=False, default="{}")
    progress = Column(Float, nullable=False, default=0.0)
    result = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.now(timezone.utc))
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    deadline = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_task_status_created", "status", "created_at"),
    )


class AgentSnapshot(Base):
    __tablename__ = "agent_snapshots"

    id = Column(String, primary_key=True, default=_uuid)
    agent_id = Column(String, nullable=False)
    agent_name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    status = Column(String, nullable=False, default="idle")
    current_task_id = Column(String, nullable=True)
    capabilities = Column(Text, nullable=False, default="[]")
    snapshot_at = Column(DateTime, nullable=False, default=datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_agent_role_snapshot", "role", "snapshot_at"),
    )


class PipelineEvent(Base):
    __tablename__ = "pipeline_events"

    id = Column(String, primary_key=True, default=_uuid)
    parent_task_id = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    source = Column(String, nullable=False)
    target = Column(String, nullable=False)
    payload = Column(Text, nullable=False, default="{}")
    timestamp = Column(DateTime, nullable=False, default=datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_pipeline_parent_type", "parent_task_id", "event_type"),
    )


class ApiUsageLog(Base):
    __tablename__ = "api_usage_logs"

    id = Column(String, primary_key=True, default=_uuid)
    provider = Column(String, nullable=False)
    model_type = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    tokens_used = Column(Integer, nullable=False, default=0)
    success = Column(Boolean, nullable=False, default=True)
    called_at = Column(DateTime, nullable=False, default=datetime.now(timezone.utc))
    error_msg = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        Index("ix_usage_provider_called", "provider", "called_at"),
    )
