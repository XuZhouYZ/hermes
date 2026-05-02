import pytest
from models.task import Task
from models.message import Message, EventType
from swarm.roles.script_writer import ScriptWriterAgent
from swarm.roles.voice import VoiceAgent
from swarm.roles.designer import DesignerAgent
from swarm.roles.editor import EditorAgent
from swarm.roles.publisher import PublisherAgent


class FakeBus:
    def __init__(self):
        self.messages: list[Message] = []

    async def publish(self, msg: Message):
        self.messages.append(msg)


@pytest.mark.asyncio
async def test_script_writer_sends_heartbeats():
    bus = FakeBus()
    agent = ScriptWriterAgent()
    agent.set_bus(bus)
    await agent.execute(Task(title="测试"))
    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) >= 3
    assert hb_msgs[-1].payload["progress"] == 100


@pytest.mark.asyncio
async def test_voice_sends_heartbeats():
    bus = FakeBus()
    agent = VoiceAgent()
    agent.set_bus(bus)
    await agent.execute(Task(title="测试"))
    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) >= 2
    assert hb_msgs[-1].payload["progress"] == 100


@pytest.mark.asyncio
async def test_designer_sends_heartbeats():
    bus = FakeBus()
    agent = DesignerAgent()
    agent.set_bus(bus)
    await agent.execute(Task(title="测试"))
    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) >= 3
    assert hb_msgs[-1].payload["progress"] == 100


@pytest.mark.asyncio
async def test_editor_sends_heartbeats():
    bus = FakeBus()
    agent = EditorAgent()
    agent.set_bus(bus)
    await agent.execute(Task(title="测试"))
    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) >= 2
    assert hb_msgs[-1].payload["progress"] == 100


@pytest.mark.asyncio
async def test_publisher_sends_heartbeats():
    bus = FakeBus()
    agent = PublisherAgent()
    agent.set_bus(bus)
    await agent.execute(Task(title="测试"))
    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) >= 3
    assert hb_msgs[-1].payload["progress"] == 100
