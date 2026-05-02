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
    registry.register(script_agent)
    registry.register(voice_agent)
    registry.register(editor_agent)
    registry.register(publisher_agent)

    # Step 1: Hermes receives command
    task = await hermes.handle_user_command("制作Docker运维视频", deadline_hours=24)
    result = await hermes.execute(task)
    assert result["mode"] == "auto"
    assert result["task_id"] == task.id

    # Step 2: Hermes published task_create to CEO
    task_create_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_TASK_CREATE]
    assert len(task_create_msgs) == 1
    assert task_create_msgs[0].target == "ceo"

    # Step 3: CEO breaks down and assigns
    await ceo.on_task_assign(task)
    plan_msgs = [m for m in bus.messages if m.event_type == EventType.CEO_PLAN]
    assert len(plan_msgs) >= 1

    assign_msgs = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assigned_roles = {m.target for m in assign_msgs}
    assert "script_writer" in assigned_roles
    assert "voice" in assigned_roles
    assert "editor" in assigned_roles
    assert "publisher" in assigned_roles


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
    assert urge_msgs[0].payload["level"] == "escalate"


@pytest.mark.asyncio
async def test_mode_switch_blocks_ceo_dispatch():
    bus = FakeBus()
    hermes = HermesAgent()
    hermes.set_bus(bus)
    hermes.set_mode("manual")

    task = await hermes.handle_user_command("做个视频")
    result = await hermes.execute(task)
    assert result["mode"] == "manual"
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