import pytest
from datetime import datetime
from enum import Enum
from models.task import Task, TaskStatus, TaskPriority
from models.agent import AgentInfo, AgentRole, AgentStatus
from models.message import Message, EventType


def test_task_creation_defaults():
    task = Task(title="测试任务", description="写一段运维文案")
    assert task.title == "测试任务"
    assert task.status == TaskStatus.PENDING
    assert task.priority == TaskPriority.NORMAL
    assert task.progress == 0.0


def test_task_status_flow():
    task = Task(title="测试")
    assert task.status == TaskStatus.PENDING
    task.status = TaskStatus.IN_PROGRESS
    assert task.status == TaskStatus.IN_PROGRESS
    task.status = TaskStatus.COMPLETED
    assert task.completed_at is not None


def test_agent_info_defaults():
    agent = AgentInfo(name="文案Agent", role=AgentRole.SCRIPT_WRITER)
    assert agent.role == AgentRole.SCRIPT_WRITER
    assert agent.status == AgentStatus.IDLE


def test_message_serialization():
    msg = Message(
        event_type=EventType.TASK_ASSIGN,
        source="ceo",
        target="script_writer",
        payload={"task_id": "t1", "content": "写一段Docker运维文案"}
    )
    data = msg.model_dump_json()
    restored = Message.model_validate_json(data)
    assert restored.event_type == EventType.TASK_ASSIGN
    assert restored.source == "ceo"
    assert restored.payload["task_id"] == "t1"