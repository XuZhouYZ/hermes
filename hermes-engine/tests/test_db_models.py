import pytest
from sqlalchemy import text

from db.database import get_engine, get_session_factory, init_db


@pytest.mark.asyncio
async def test_engine_creates_and_connects():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1
    await engine.dispose()


@pytest.mark.asyncio
async def test_init_db_creates_tables():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    async with session_factory() as session:
        result = await session.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))
        tables = [row[0] for row in result]
        assert "task_records" in tables
    await engine.dispose()


from db.models import TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog


@pytest.mark.asyncio
async def test_task_record_crud():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    async with session_factory() as session:
        record = TaskRecord(
            id="t-1",
            title="测试任务",
            status="pending",
            priority="normal",
            assigned_to="script_writer",
            payload="{}",
            progress=0.0,
        )
        session.add(record)
        await session.commit()
        fetched = await session.get(TaskRecord, "t-1")
        assert fetched.title == "测试任务"
        assert fetched.status == "pending"
    await engine.dispose()


@pytest.mark.asyncio
async def test_agent_snapshot_crud():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    async with session_factory() as session:
        snap = AgentSnapshot(
            id="s-1",
            agent_id="a-1",
            agent_name="文案Agent",
            role="script_writer",
            status="busy",
            capabilities='["writing"]',
        )
        session.add(snap)
        await session.commit()
        fetched = await session.get(AgentSnapshot, "s-1")
        assert fetched.agent_name == "文案Agent"
    await engine.dispose()


@pytest.mark.asyncio
async def test_pipeline_event_crud():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    async with session_factory() as session:
        event = PipelineEvent(
            id="e-1",
            parent_task_id="p-1",
            event_type="pipeline:start",
            source="runner",
            target="ceo",
            payload="{}",
        )
        session.add(event)
        await session.commit()
        fetched = await session.get(PipelineEvent, "e-1")
        assert fetched.event_type == "pipeline:start"
    await engine.dispose()


@pytest.mark.asyncio
async def test_api_usage_log_crud():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    async with session_factory() as session:
        log = ApiUsageLog(
            id="u-1",
            provider="nvidia_nim",
            model_type="text",
            model_name="llama-3.3",
            tokens_used=100,
            success=True,
            duration_ms=250,
        )
        session.add(log)
        await session.commit()
        fetched = await session.get(ApiUsageLog, "u-1")
        assert fetched.provider == "nvidia_nim"
        assert fetched.duration_ms == 250
    await engine.dispose()
