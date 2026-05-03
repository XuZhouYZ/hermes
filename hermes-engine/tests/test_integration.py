import pytest
from models.task import Task
from models.message import Message, EventType
from models.agent import AgentRole
from hermes.agent import HermesAgent
from ceo.agent import CEOAgent
from swarm.registry import AgentRegistry
from swarm.roles.script_writer import ScriptWriterAgent
from swarm.roles.voice import VoiceAgent
from swarm.roles.editor import EditorAgent
from swarm.roles.publisher import PublisherAgent
from swarm.roles.designer import DesignerAgent


class FakeBus:
    def __init__(self):
        self.messages: list[Message] = []

    async def publish(self, msg: Message):
        self.messages.append(msg)

    async def close(self):
        pass


@pytest.mark.asyncio
async def test_full_pipeline_hermes_to_ceo_to_subagent():
    bus = FakeBus()

    hermes = HermesAgent()
    hermes.set_bus(bus)

    ceo = CEOAgent()
    ceo.set_bus(bus)

    registry = AgentRegistry()
    script_agent = ScriptWriterAgent()
    script_agent.set_bus(bus)
    voice_agent = VoiceAgent()
    voice_agent.set_bus(bus)
    editor_agent = EditorAgent()
    editor_agent.set_bus(bus)
    publisher_agent = PublisherAgent()
    publisher_agent.set_bus(bus)
    designer_agent = DesignerAgent()
    designer_agent.set_bus(bus)
    registry.register(script_agent)
    registry.register(voice_agent)
    registry.register(editor_agent)
    registry.register(publisher_agent)
    registry.register(designer_agent)

    # Step 1: Hermes receives command
    task = hermes.handle_user_command("制作Docker运维视频", deadline_hours=24)
    result = await hermes.execute(task)
    assert result["mode"] == "auto"
    assert result["task_id"] == task.id

    # Step 2: Hermes published task_create to CEO
    task_create_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_TASK_CREATE]
    assert len(task_create_msgs) == 1
    assert task_create_msgs[0].target == "ceo"

    # Step 3: CEO breaks down and starts pipeline via Runner
    ceo_result = await ceo.execute(task)
    plan_msgs = [m for m in bus.messages if m.event_type == EventType.CEO_PLAN]
    assert len(plan_msgs) >= 1

    # Pipeline Runner dispatched (phase-parallel, phase 0 = script_writer only)
    pipeline_msgs = [m for m in bus.messages if m.event_type == EventType.PIPELINE_START]
    assert len(pipeline_msgs) == 1

    assign_msgs = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assigned_roles = {m.target for m in assign_msgs}
    assert "script_writer" in assigned_roles  # Phase 0 dispatched immediately

    # Step 4: Complete script_writer → Phase 1 (voice + designer) should dispatch
    script_subtask_id = ceo.active_plans[task.id][0].id
    complete_msg = Message(
        event_type=EventType.TASK_COMPLETE,
        source="script_writer",
        target="runner",
        payload={"task_id": script_subtask_id, "result": {"status": "draft"}},
    )
    await ceo.runner.on_subtask_complete(complete_msg)

    # Now phase 1 roles should be assigned
    assign_msgs_after = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assigned_after = {m.target for m in assign_msgs_after}
    assert "voice" in assigned_after
    assert "designer" in assigned_after


@pytest.mark.asyncio
async def test_supervisor_detects_overdue():
    from datetime import datetime, timedelta
    from hermes.supervisor import Supervisor

    bus = FakeBus()

    sup = Supervisor()
    task = Task(
        title="紧急任务",
        deadline=datetime.utcnow() - timedelta(hours=1),
        created_at=datetime.utcnow() - timedelta(hours=3),
    )
    await sup.urge(task, bus)
    urge_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_URGE]
    assert len(urge_msgs) >= 1
    assert urge_msgs[0].payload["action"] == "escalate"


@pytest.mark.asyncio
async def test_mode_switch_blocks_ceo_dispatch():
    bus = FakeBus()
    hermes = HermesAgent()
    hermes.set_bus(bus)
    hermes.set_mode("manual")

    task = hermes.handle_user_command("做个视频")
    result = await hermes.execute(task)
    assert result["status"] == "pending_user_action"

    # No CEO dispatch in manual mode
    task_create_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_TASK_CREATE]
    assert len(task_create_msgs) == 0


@pytest.mark.asyncio
async def test_subagent_execute_and_complete():
    bus = FakeBus()
    script_agent = ScriptWriterAgent()
    script_agent.set_bus(bus)

    task = Task(title="写一篇运维文章")
    result = await script_agent.execute(task)
    assert result["status"] == "draft"
    assert "script" in result
    assert task.title in result["script"]


@pytest.mark.asyncio
async def test_ceo_agent_publishes_plan():
    bus = FakeBus()
    ceo = CEOAgent()
    ceo.set_bus(bus)

    task = Task(title="集成测试视频")
    result = await ceo.execute(task)
    assert result["status"] == "planned"
    assert result["total_subtasks"] >= 4

    plan_msgs = [m for m in bus.messages if m.event_type == EventType.CEO_PLAN]
    assert len(plan_msgs) == 1


@pytest.mark.asyncio
async def test_editor_dual_track_cloud_and_capcut():
    """EditorAgent switches between cloud (FFmpeg) and capcut based on edit_mode."""
    bus = FakeBus()
    editor_agent = EditorAgent()
    editor_agent.set_bus(bus)

    task_cloud = Task(title="视频剪辑", payload={"edit_mode": "cloud"})
    cloud_result = await editor_agent.execute(task_cloud)
    assert cloud_result["editor"] == "ffmpeg"
    assert cloud_result["edit_mode"] == "cloud"

    task_capcut = Task(title="视频剪辑", payload={"edit_mode": "capcut", "template_id": "tmpl-1"})
    capcut_result = await editor_agent.execute(task_capcut)
    assert capcut_result["editor"] == "capcut"
    assert capcut_result["edit_mode"] == "capcut"


@pytest.mark.asyncio
async def test_editor_dual_track_defaults_to_cloud():
    """When no edit_mode specified, EditorAgent defaults to cloud."""
    bus = FakeBus()
    editor_agent = EditorAgent()
    editor_agent.set_bus(bus)

    task = Task(title="测试视频")
    result = await editor_agent.execute(task)
    assert result["edit_mode"] == "cloud"
    assert result["editor"] == "ffmpeg"


@pytest.mark.asyncio
async def test_pipeline_runner_integration():
    """Full integration: CEO → PipelineRunner → sub-agents execute with heartbeats."""
    bus = FakeBus()

    ceo = CEOAgent()
    ceo.set_bus(bus)

    task = Task(title="Docker入门视频")
    result = await ceo.execute(task)
    assert result["status"] == "planned"

    start_msgs = [m for m in bus.messages if m.event_type == EventType.PIPELINE_START]
    assert len(start_msgs) == 1
    assert start_msgs[0].payload["parent_task_id"] == task.id

    assign_msgs = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assert len(assign_msgs) >= 1

    phase1_assign = [m for m in assign_msgs if m.target == "script_writer"]
    assert len(phase1_assign) == 1
    subtask = Task(**phase1_assign[0].payload["task"])

    script_agent = ScriptWriterAgent()
    script_agent.set_bus(bus)
    script_result = await script_agent.execute(subtask)

    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) >= 3

    complete_msg = Message(
        event_type=EventType.TASK_COMPLETE,
        source="script_writer",
        target="runner",
        payload={"task_id": subtask.id, "result": script_result},
    )
    await ceo.runner.on_subtask_complete(complete_msg)

    assign_msgs_after = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assigned_after = {m.target for m in assign_msgs_after}
    assert "script_writer" in assigned_after
    assert "voice" in assigned_after or "designer" in assigned_after

    status_msgs = [m for m in bus.messages if m.event_type == EventType.PIPELINE_STATUS]
    assert len(status_msgs) >= 1


@pytest.mark.asyncio
async def test_pipeline_escalation_flow():
    """Test that runner escalates to CEO after retries exhausted."""
    bus = FakeBus()

    from pipeline.runner import PipelineRunner
    from pipeline.config import PipelineConfig

    config = PipelineConfig(max_retries=2)
    runner = PipelineRunner(config=config)
    runner.set_bus(bus)

    subtask = Task(title="脚本", assigned_to="script_writer", parent_task_id="p1")
    await runner.start_pipeline(parent_task_id="p1", subtasks=[subtask])

    for retry in range(3):
        fail_msg = Message(
            event_type=EventType.SUBTASK_FAILED,
            source="script_writer",
            target="runner",
            payload={
                "task_id": subtask.id,
                "retry_count": retry,
                "error": "AI model timeout",
            },
        )
        await runner.on_subtask_failed(fail_msg)

    escalate_msgs = [m for m in bus.messages if m.event_type == EventType.RUNNER_ESCALATE]
    assert len(escalate_msgs) >= 1
    assert escalate_msgs[0].target == "ceo"


@pytest.mark.asyncio
async def test_task_persisted_to_db():
    """Verify that creating a task via Hermes writes to DB."""
    from db.database import get_engine, get_session_factory, init_db
    from db.crud import DBWriter
    from db.models import TaskRecord
    from sqlalchemy import select

    engine = get_engine("sqlite+aiosqlite:///:memory:")
    sf = get_session_factory(engine)
    await init_db(engine)

    db = DBWriter(sf)
    bus = FakeBus()

    hermes = HermesAgent()
    hermes.set_bus(bus)
    hermes.set_db(db)

    task = hermes.handle_user_command("制作Docker视频")
    await hermes.execute(task)

    async with sf() as session:
        result = await session.execute(select(TaskRecord).where(TaskRecord.id == task.id))
        record = result.scalar_one_or_none()
        assert record is not None
        assert record.title == "制作Docker视频"

    await engine.dispose()


@pytest.mark.asyncio
async def test_pipeline_event_persisted():
    """Verify that pipeline events are written to DB."""
    from db.database import get_engine, get_session_factory, init_db
    from db.crud import DBWriter
    from db.models import PipelineEvent
    from sqlalchemy import select

    engine = get_engine("sqlite+aiosqlite:///:memory:")
    sf = get_session_factory(engine)
    await init_db(engine)

    db = DBWriter(sf)
    bus = FakeBus()

    ceo = CEOAgent()
    ceo.set_bus(bus)
    ceo.set_db(db)

    task = Task(title="集成测试视频")
    await ceo.execute(task)

    async with sf() as session:
        result = await session.execute(
            select(PipelineEvent).where(PipelineEvent.parent_task_id == task.id)
        )
        events = result.scalars().all()
        assert len(events) >= 1

    await engine.dispose()