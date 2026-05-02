import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

from models.task import Task, TaskStatus
from models.agent import AgentRole
from models.message import Message, EventType
from hermes.supervisor import Supervisor
from hermes.mode_manager import ModeManager, SystemMode


# ---------------------------------------------------------------------------
# Supervisor tests
# ---------------------------------------------------------------------------

def test_supervisor_check_no_deadline():
    sup = Supervisor()
    task = Task(title="无期限任务")
    assert sup.check(task) is None


def test_supervisor_check_past_deadline():
    sup = Supervisor()
    task = Task(
        title="已过期",
        deadline=datetime.utcnow() - timedelta(hours=1),
    )
    result = sup.check(task)
    assert result == "escalate"


def test_supervisor_check_completed_returns_none():
    sup = Supervisor()
    task = Task(
        title="已完成",
        status=TaskStatus.COMPLETED,
        deadline=datetime.utcnow() - timedelta(hours=1),
    )
    assert sup.check(task) is None


def test_supervisor_check_failed_returns_none():
    sup = Supervisor()
    task = Task(
        title="已失败",
        status=TaskStatus.FAILED,
        deadline=datetime.utcnow() - timedelta(hours=1),
    )
    assert sup.check(task) is None


def test_supervisor_check_100_percent_elapsed():
    # When 100% of the time window has elapsed, "warning" fires *unless*
    # the deadline has also passed, in which case "escalate" takes priority.
    sup = Supervisor()
    task = Task(
        title="刚好到期",
        deadline=datetime.utcnow(),
        created_at=datetime.utcnow() - timedelta(hours=1),
    )
    result = sup.check(task)
    # By the time check() runs the deadline has technically passed, so
    # this escalates rather than staying at "warning".
    assert result == "escalate"


def test_supervisor_check_80_percent_reminder():
    sup = Supervisor()
    task = Task(
        title="快到期80%",
        deadline=datetime.utcnow() + timedelta(minutes=12),
        created_at=datetime.utcnow() - timedelta(hours=1),
    )
    result = sup.check(task)
    # With 48 min elapsed out of 60 min total (deadline T+60, now at T+48),
    # that's ~80%. Should return "reminder".
    assert result == "reminder"


def test_supervisor_check_below_80_returns_none():
    sup = Supervisor()
    task = Task(
        title="时间充裕",
        deadline=datetime.utcnow() + timedelta(hours=10),
        created_at=datetime.utcnow() - timedelta(hours=1),
    )
    result = sup.check(task)
    assert result is None


def test_supervisor_urge_publishes_when_needed():
    import asyncio
    sup = Supervisor()
    task = Task(
        title="快过期任务",
        deadline=datetime.utcnow() + timedelta(minutes=5),
        created_at=datetime.utcnow() - timedelta(hours=2),
    )
    bus = AsyncMock()
    asyncio.run(sup.urge(task, bus))
    assert bus.publish.called
    call_args = bus.publish.call_args[0][0]
    assert call_args.event_type == EventType.HERMES_URGE
    assert call_args.source == "hermes"


def test_supervisor_urge_noop_when_no_deadline():
    import asyncio
    sup = Supervisor()
    task = Task(title="无期限")
    bus = AsyncMock()
    asyncio.run(sup.urge(task, bus))
    assert not bus.publish.called


def test_supervisor_custom_check_interval():
    sup = Supervisor(check_interval=60)
    assert sup.check_interval == 60


# ---------------------------------------------------------------------------
# ModeManager tests
# ---------------------------------------------------------------------------

def test_mode_manager_default():
    mm = ModeManager()
    assert mm.current_mode == SystemMode.AUTO


def test_mode_manager_toggle():
    mm = ModeManager()
    mm.switch(SystemMode.MANUAL)
    assert mm.current_mode == SystemMode.MANUAL
    mm.switch(SystemMode.AUTO)
    assert mm.current_mode == SystemMode.AUTO


def test_mode_manager_is_manual():
    mm = ModeManager()
    mm.switch(SystemMode.MANUAL)
    assert mm.is_manual is True
    mm.switch(SystemMode.AUTO)
    assert mm.is_manual is False


def test_mode_manager_toggle_method():
    mm = ModeManager()
    assert mm.current_mode == SystemMode.AUTO
    mm.toggle()
    assert mm.current_mode == SystemMode.MANUAL
    mm.toggle()
    assert mm.current_mode == SystemMode.AUTO


# ---------------------------------------------------------------------------
# HermesAgent tests
# ---------------------------------------------------------------------------

class FakeBus:
    """Synchronous fake bus so HermesAgent tests don't need asyncio."""
    def __init__(self):
        self.published = []

    async def publish(self, msg):
        self.published.append(msg)


@pytest.fixture
def fake_bus():
    return FakeBus()


@pytest.fixture
def hermes_agent(fake_bus):
    from hermes.agent import HermesAgent
    agent = HermesAgent(name="hermes")
    agent.set_bus(fake_bus)
    return agent


def test_hermes_agent_role(hermes_agent):
    assert hermes_agent.info.role == AgentRole.HERMES


def test_hermes_agent_has_supervisor_and_mode_manager(hermes_agent):
    assert isinstance(hermes_agent.supervisor, Supervisor)
    assert isinstance(hermes_agent.mode_manager, ModeManager)


@pytest.mark.asyncio
async def test_hermes_agent_execute_auto(hermes_agent, fake_bus):
    task = Task(title="写一篇运维文章", description="Docker 最佳实践")
    result = await hermes_agent.execute(task)
    # Result should be a dict
    assert isinstance(result, dict)
    # Should have published a HERMES_TASK_CREATE message
    assert len(fake_bus.published) >= 1
    msg = fake_bus.published[0]
    assert msg.event_type == EventType.HERMES_TASK_CREATE
    assert msg.source == "hermes"
    assert msg.target == "ceo"
    assert msg.payload["title"] == "写一篇运维文章"


@pytest.mark.asyncio
async def test_hermes_agent_execute_manual(hermes_agent, fake_bus):
    hermes_agent.set_mode(SystemMode.MANUAL)
    task = Task(title="手动任务")
    result = await hermes_agent.execute(task)
    assert result["status"] == "pending_user_action"
    assert "manual" in result["message"].lower()
    # In manual mode, no HERMES_TASK_CREATE should be published
    create_msgs = [m for m in fake_bus.published if m.event_type == EventType.HERMES_TASK_CREATE]
    assert len(create_msgs) == 0


def test_hermes_agent_handle_user_command(hermes_agent):
    task = hermes_agent.handle_user_command("写一篇 Docker 文章", deadline_hours=48)
    assert task.title == "写一篇 Docker 文章"
    assert task.deadline is not None
    from datetime import datetime
    expected_deadline = datetime.utcnow() + timedelta(hours=48)
    delta = abs((task.deadline - expected_deadline).total_seconds())
    assert delta < 5  # within 5 seconds tolerance


def test_hermes_agent_handle_user_command_default_deadline(hermes_agent):
    task = hermes_agent.handle_user_command("写一篇 Docker 文章")
    from datetime import datetime
    expected_deadline = datetime.utcnow() + timedelta(hours=24)
    delta = abs((task.deadline - expected_deadline).total_seconds())
    assert delta < 5


def test_hermes_agent_set_mode(hermes_agent):
    hermes_agent.set_mode(SystemMode.MANUAL)
    assert hermes_agent.mode_manager.current_mode == SystemMode.MANUAL
    hermes_agent.set_mode(SystemMode.AUTO)
    assert hermes_agent.mode_manager.current_mode == SystemMode.AUTO


@pytest.mark.asyncio
async def test_hermes_agent_run_supervision_cycle(hermes_agent, fake_bus):
    # Push a few tasks with different states
    from datetime import datetime, timedelta
    t1 = Task(
        title="正常任务",
        created_at=datetime.utcnow() - timedelta(hours=1),
        deadline=datetime.utcnow() + timedelta(hours=10),
        status=TaskStatus.IN_PROGRESS,
    )
    t2 = Task(
        title="过期任务",
        created_at=datetime.utcnow() - timedelta(hours=3),
        deadline=datetime.utcnow() - timedelta(hours=1),
        status=TaskStatus.IN_PROGRESS,
    )
    t3 = Task(
        title="已完成",
        status=TaskStatus.COMPLETED,
    )
    hermes_agent._active_tasks = [t1, t2, t3]

    await hermes_agent.run_supervision_cycle(fake_bus)

    # t2 should have been urged (escalate)
    # t3 should be skipped (completed)
    # t1 should have no action (far from deadline)
    urge_msgs = [m for m in fake_bus.published if m.event_type == EventType.HERMES_URGE]
    # Only t2 should trigger an urge (escalate)
    assert len(urge_msgs) >= 1
    assert any(m.payload["task_id"] == t2.id for m in urge_msgs)
    assert not any(m.payload["task_id"] == t1.id for m in urge_msgs)