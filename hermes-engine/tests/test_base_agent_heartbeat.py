import pytest
from models.agent import AgentRole
from models.task import Task
from models.message import Message, EventType
from swarm.base import BaseAgent


class HeartbeatTestAgent(BaseAgent):
    async def execute(self, task: Task) -> dict:
        for i in range(3):
            await self.send_heartbeat(task.id, i * 33)
        return {"status": "done"}


class FakeBus:
    def __init__(self):
        self.messages: list[Message] = []

    async def publish(self, msg: Message):
        self.messages.append(msg)


@pytest.mark.asyncio
async def test_agent_sends_heartbeat():
    bus = FakeBus()
    agent = HeartbeatTestAgent("测试Agent", AgentRole.GENERALIST, ["test"])
    agent.set_bus(bus)

    task = Task(title="测试心跳")
    await agent.execute(task)

    hb_msgs = [m for m in bus.messages if m.event_type == EventType.SUBTASK_HEARTBEAT]
    assert len(hb_msgs) == 3
    assert hb_msgs[0].payload["progress"] == 0
    assert hb_msgs[1].payload["progress"] == 33
    assert hb_msgs[2].payload["progress"] == 66


@pytest.mark.asyncio
async def test_send_heartbeat_no_bus_safe():
    agent = HeartbeatTestAgent("测试", AgentRole.GENERALIST, ["test"])
    await agent.send_heartbeat("t1", 50)
