import pytest
from datetime import datetime, timedelta
from models.task import Task
from models.message import Message, EventType
from pipeline.runner import PipelineRunner
from pipeline.config import PipelineConfig
from pipeline.state import StageState


class FakeBus:
    def __init__(self):
        self.messages: list[Message] = []

    async def publish(self, msg: Message):
        self.messages.append(msg)


@pytest.fixture
def bus():
    return FakeBus()


@pytest.fixture
def runner(bus):
    r = PipelineRunner()
    r.set_bus(bus)
    return r


def make_subtask(title: str, role: str, parent_id: str = "p1") -> Task:
    return Task(title=title, assigned_to=role, parent_task_id=parent_id)


@pytest.mark.asyncio
async def test_runner_starts_pipeline_and_publishes_event(runner, bus):
    subtasks = [
        make_subtask("写脚本", "script_writer"),
    ]
    result = await runner.start_pipeline(parent_task_id="p1", subtasks=subtasks)
    assert result["status"] == "running"

    start_msgs = [m for m in bus.messages if m.event_type == EventType.PIPELINE_START]
    assert len(start_msgs) == 1
    assert start_msgs[0].payload["parent_task_id"] == "p1"


@pytest.mark.asyncio
async def test_runner_dispatches_subtasks_by_phase(runner, bus):
    subtasks = [
        make_subtask("脚本", "script_writer"),
        make_subtask("配音", "voice"),
        make_subtask("封面", "designer"),
        make_subtask("剪辑", "editor"),
        make_subtask("发布", "publisher"),
    ]
    await runner.start_pipeline(parent_task_id="p1", subtasks=subtasks)

    assign_msgs = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assigned_roles = [m.payload["task"]["assigned_to"] for m in assign_msgs]
    assert "script_writer" in assigned_roles


@pytest.mark.asyncio
async def test_runner_reports_status_on_subtask_complete(runner, bus):
    subtasks = [
        make_subtask("脚本", "script_writer"),
        make_subtask("配音", "voice"),
    ]
    await runner.start_pipeline(parent_task_id="p1", subtasks=subtasks)

    complete_msg = Message(
        event_type=EventType.TASK_COMPLETE,
        source="script_writer",
        target="runner",
        payload={"task_id": subtasks[0].id, "result": {"script": "脚本内容"}},
    )
    await runner.on_subtask_complete(complete_msg)

    status_msgs = [m for m in bus.messages if m.event_type == EventType.PIPELINE_STATUS]
    assert len(status_msgs) >= 1


@pytest.mark.asyncio
async def test_runner_completes_pipeline_when_all_stages_done(runner, bus):
    subtasks = [
        make_subtask("脚本", "script_writer"),
    ]
    await runner.start_pipeline(parent_task_id="p1", subtasks=subtasks)

    complete_msg = Message(
        event_type=EventType.TASK_COMPLETE,
        source="script_writer",
        target="runner",
        payload={"task_id": subtasks[0].id, "result": {"script": "done"}},
    )
    await runner.on_subtask_complete(complete_msg)

    done_msgs = [m for m in bus.messages if m.event_type == EventType.PIPELINE_COMPLETE]
    assert len(done_msgs) == 1
    assert done_msgs[0].payload["parent_task_id"] == "p1"


@pytest.mark.asyncio
async def test_runner_urges_on_heartbeat_timeout(runner, bus):
    subtasks = [
        make_subtask("脚本", "script_writer"),
    ]
    await runner.start_pipeline(parent_task_id="p1", subtasks=subtasks)

    parent_id = "p1"
    runner._active_pipelines[parent_id].stages[0]["state"] = StageState.IN_PROGRESS
    runner._last_heartbeat["script_writer"] = datetime.utcnow() - timedelta(seconds=60)

    await runner._check_heartbeat_timeouts(parent_id)

    urge_msgs = [m for m in bus.messages if m.event_type == EventType.RUNNER_URGE]
    assert len(urge_msgs) >= 1
    assert urge_msgs[-1].target == "script_writer"


@pytest.mark.asyncio
async def test_runner_retries_after_three_urges(runner, bus):
    subtasks = [
        make_subtask("脚本", "script_writer"),
    ]
    await runner.start_pipeline(parent_task_id="p1", subtasks=subtasks)

    parent_id = "p1"
    stage = runner._active_pipelines[parent_id].stages[0]
    stage["state"] = StageState.IN_PROGRESS
    runner._urge_counts["script_writer"] = 3
    runner._last_heartbeat["script_writer"] = datetime.utcnow() - timedelta(seconds=60)

    await runner._check_heartbeat_timeouts(parent_id)

    retry_msgs = [m for m in bus.messages if m.event_type == EventType.RUNNER_RETRY]
    assert len(retry_msgs) >= 1
    assert retry_msgs[-1].target == "script_writer"
