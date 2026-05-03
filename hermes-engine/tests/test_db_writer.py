import pytest
import pytest_asyncio

from db.database import get_engine, get_session_factory, init_db
from db.crud import DBWriter
from db.models import TaskRecord, PipelineEvent, ApiUsageLog, AgentSnapshot
from models.task import Task
from models.message import Message, EventType


@pytest_asyncio.fixture
async def db():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    writer = DBWriter(session_factory)
    yield writer, session_factory
    await engine.dispose()


@pytest.mark.asyncio
async def test_save_task_inserts_new(db):
    writer, sf = db
    task = Task(title="测试任务", assigned_to="script_writer")
    await writer.save_task(task)
    async with sf() as session:
        record = await session.get(TaskRecord, task.id)
        assert record is not None
        assert record.title == "测试任务"


@pytest.mark.asyncio
async def test_save_task_upserts_existing(db):
    writer, sf = db
    task = Task(title="原始标题")
    await writer.save_task(task)
    task.status = "in_progress"
    await writer.save_task(task)
    async with sf() as session:
        record = await session.get(TaskRecord, task.id)
        assert record.status == "in_progress"


@pytest.mark.asyncio
async def test_update_task_status(db):
    writer, sf = db
    task = Task(title="测试")
    await writer.save_task(task)
    await writer.update_task_status(task.id, "completed", 100.0)
    async with sf() as session:
        record = await session.get(TaskRecord, task.id)
        assert record.status == "completed"
        assert record.progress == 100.0
        assert record.completed_at is not None


@pytest.mark.asyncio
async def test_save_pipeline_event(db):
    writer, sf = db
    msg = Message(
        event_type=EventType.PIPELINE_START,
        source="runner",
        target="ceo",
        payload={"parent_task_id": "p-1"},
    )
    await writer.save_pipeline_event(msg)
    async with sf() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(PipelineEvent).where(PipelineEvent.parent_task_id == "p-1")
        )
        events = result.scalars().all()
        assert len(events) == 1
        assert events[0].event_type == "pipeline:start"


@pytest.mark.asyncio
async def test_save_api_usage(db):
    writer, sf = db
    await writer.save_api_usage(
        provider="deepseek",
        model_type="text",
        model_name="deepseek-chat",
        tokens_used=50,
        success=True,
        duration_ms=120,
    )
    async with sf() as session:
        from sqlalchemy import select

        result = await session.execute(select(ApiUsageLog))
        logs = result.scalars().all()
        assert len(logs) == 1
        assert logs[0].provider == "deepseek"
        assert logs[0].duration_ms == 120


@pytest.mark.asyncio
async def test_save_agent_snapshot(db):
    writer, sf = db
    from models.agent import AgentInfo, AgentRole, AgentStatus

    agents = [
        AgentInfo(
            name="文案Agent",
            role=AgentRole.SCRIPT_WRITER,
            status=AgentStatus.BUSY,
            capabilities=["writing"],
        ),
        AgentInfo(
            name="配音Agent",
            role=AgentRole.VOICE,
            status=AgentStatus.IDLE,
            capabilities=["tts"],
        ),
    ]
    await writer.save_agent_snapshot(agents)
    async with sf() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(AgentSnapshot).order_by(AgentSnapshot.agent_name)
        )
        snaps = result.scalars().all()
        assert len(snaps) == 2
        assert snaps[0].agent_name == "文案Agent"
        assert snaps[0].status == "busy"
        assert snaps[1].agent_name == "配音Agent"
        assert snaps[1].status == "idle"
