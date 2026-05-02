# tests/test_ceo.py
import pytest
from models.task import Task, TaskStatus
from models.agent import AgentRole
from ceo.planner import CEPlanner
from ceo.scheduler import CEOScheduler


def test_planner_breakdown_video_task():
    planner = CEPlanner()
    task = Task(title="制作网络运维视频", description="关于Docker容器运维的5分钟视频")
    subtasks = planner.breakdown(task)
    assert len(subtasks) >= 4
    roles = [st.assigned_to for st in subtasks]
    assert AgentRole.SCRIPT_WRITER.value in roles
    assert AgentRole.VOICE.value in roles
    assert AgentRole.EDITOR.value in roles
    assert AgentRole.PUBLISHER.value in roles


def test_planner_breakdown_generates_titles():
    planner = CEPlanner()
    task = Task(title="做一个Python教学视频")
    subtasks = planner.breakdown(task)
    assert all(st.title for st in subtasks)
    assert all(st.parent_task_id == task.id for st in subtasks)


def test_scheduler_dispatch_order():
    scheduler = CEOScheduler()
    subtasks = [
        Task(title="A-写文案", assigned_to="script_writer"),
        Task(title="B-配音", assigned_to="voice"),
        Task(title="C-剪辑", assigned_to="editor"),
    ]
    order = scheduler.determine_order(subtasks)
    assert order[0].assigned_to == "script_writer"
    assert order[-1].assigned_to == "editor"


def test_scheduler_parallel_groups():
    scheduler = CEOScheduler()
    subtasks = [
        Task(title="A-写文案", assigned_to="script_writer"),
        Task(title="B-设计封面", assigned_to="designer"),
        Task(title="C-配音", assigned_to="voice"),
        Task(title="D-剪辑", assigned_to="editor"),
    ]
    groups = scheduler.group_parallel(subtasks)
    stage1_roles = [t.assigned_to for t in groups[0]]
    assert "script_writer" in stage1_roles
    assert len(groups) == len(subtasks)  # each role has distinct pipeline order


@pytest.mark.asyncio
async def test_ceo_agent_breakdown_and_assign():
    """Verify that CEOAgent breaks down a task and publishes plan + starts pipeline."""
    from ceo.agent import CEOAgent
    from models.message import Message, EventType

    sent_messages = []

    class FakeBus:
        async def publish(self, msg: Message):
            sent_messages.append(msg)

    agent = CEOAgent()
    bus = FakeBus()
    agent.set_bus(bus)

    task = Task(title="制作视频")
    result = await agent.execute(task)

    plan_msgs = [m for m in sent_messages if m.event_type == EventType.CEO_PLAN]
    pipeline_msgs = [m for m in sent_messages if m.event_type == EventType.PIPELINE_START]

    assert len(plan_msgs) == 1
    assert len(pipeline_msgs) == 1
    assert plan_msgs[0].payload["parent_task_id"] == task.id
    assert result["status"] == "planned"


@pytest.mark.asyncio
async def test_ceo_agent_inherits_base():
    from ceo.agent import CEOAgent
    from models.agent import AgentRole, AgentStatus

    agent = CEOAgent()
    assert agent.info.role == AgentRole.CEO
    assert agent.info.status == AgentStatus.IDLE
    assert "planning" in agent.info.capabilities
    assert "scheduling" in agent.info.capabilities
    assert "coordination" in agent.info.capabilities