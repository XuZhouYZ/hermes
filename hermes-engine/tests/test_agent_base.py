# tests/test_agent_base.py
import pytest
from models.agent import AgentInfo, AgentRole, AgentStatus
from models.task import Task, TaskStatus
from models.message import Message, EventType
from swarm.base import BaseAgent
from swarm.registry import AgentRegistry


class DummyAgent(BaseAgent):
    def __init__(self, name="dummy", role=AgentRole.GENERALIST):
        super().__init__(name, role, [])
        self.last_task = None
        self.executed = False

    async def execute(self, task: Task) -> dict:
        self.executed = True
        self.last_task = task
        return {"status": "ok", "result": f"handled {task.title}"}


@pytest.mark.asyncio
async def test_agent_info():
    agent = DummyAgent("测试Agent", AgentRole.SCRIPT_WRITER)
    assert agent.info.role == AgentRole.SCRIPT_WRITER
    assert agent.info.name == "测试Agent"
    assert agent.info.status == AgentStatus.IDLE


@pytest.mark.asyncio
async def test_agent_on_task_assign():
    agent = DummyAgent()
    task = Task(title="写文案", description="一篇运维文章")
    await agent.on_task_assign(task)
    assert agent.info.status == AgentStatus.BUSY
    assert agent.executed
    assert agent.last_task.title == "写文案"


@pytest.mark.asyncio
async def test_agent_report_progress():
    agent = DummyAgent()
    task = Task(title="测试")
    await agent.on_task_assign(task)
    await agent.report_progress(task.id, 50.0)
    # progress logging doesn't fail
    assert True


@pytest.mark.asyncio
async def test_registry_register_and_get():
    registry = AgentRegistry()
    agent = DummyAgent("文案", AgentRole.SCRIPT_WRITER)
    registry.register(agent)
    assert registry.get(AgentRole.SCRIPT_WRITER) is agent
    assert len(registry.list_all()) == 1


@pytest.mark.asyncio
async def test_registry_get_nonexistent():
    registry = AgentRegistry()
    assert registry.get(AgentRole.CEO) is None


@pytest.mark.asyncio
async def test_registry_list_by_status():
    registry = AgentRegistry()
    a1 = DummyAgent("A", AgentRole.SCRIPT_WRITER)
    a2 = DummyAgent("B", AgentRole.DESIGNER)
    registry.register(a1)
    registry.register(a2)
    idle_agents = registry.list_by_status(AgentStatus.IDLE)
    assert len(idle_agents) == 2