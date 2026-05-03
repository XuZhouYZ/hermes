import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from db.database import get_engine, get_session_factory, init_db
from db.crud import DBWriter
from db.models import TaskRecord, ApiUsageLog
from models.task import Task


@pytest_asyncio.fixture
async def app_with_db():
    from api.app_factory import create_app
    from hermes.agent import HermesAgent
    from ceo.agent import CEOAgent
    from swarm.registry import AgentRegistry

    engine = get_engine("sqlite+aiosqlite:///:memory:")
    sf = get_session_factory(engine)
    await init_db(engine)
    db_writer = DBWriter(sf)

    hermes = HermesAgent()
    ceo = CEOAgent()
    registry = AgentRegistry()

    application = create_app(hermes, ceo, registry)

    # Override with in-memory DB
    application.state.db_engine = engine
    application.state.db_session_factory = sf
    application.state.db_writer = db_writer

    yield application, db_writer, sf

    await engine.dispose()


@pytest.mark.asyncio
async def test_tasks_summary_empty(app_with_db):
    application, _, _ = app_with_db
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/tasks/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 0
    assert "by_status" in data


@pytest.mark.asyncio
async def test_tasks_summary_with_data(app_with_db):
    application, db_writer, _ = app_with_db
    task = Task(title="Docker视频")
    await db_writer.save_task(task)

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/tasks/summary")
    data = resp.json()
    assert data["total"] == 1
    assert data["by_status"]["pending"] == 1


@pytest.mark.asyncio
async def test_agents_endpoint(app_with_db):
    application, _, _ = app_with_db
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/agents")
    assert resp.status_code == 200
    data = resp.json()
    assert "agents" in data


@pytest.mark.asyncio
async def test_api_usage_endpoint(app_with_db):
    application, db_writer, _ = app_with_db
    await db_writer.save_api_usage(
        "nvidia_nim", "text", "llama-3.3",
        tokens_used=100, success=True, duration_ms=200,
    )

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/api-usage")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["providers"]) >= 1
    assert data["providers"][0]["name"] == "nvidia_nim"


@pytest.mark.asyncio
async def test_alerts_endpoint(app_with_db):
    application, _, _ = app_with_db
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/alerts")
    assert resp.status_code == 200
    assert "alerts" in resp.json()


@pytest.mark.asyncio
async def test_cost_endpoint(app_with_db):
    application, db_writer, _ = app_with_db
    await db_writer.save_api_usage(
        "deepseek", "text", "deepseek-chat",
        tokens_used=500, success=True, duration_ms=100,
    )

    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/cost")
    assert resp.status_code == 200
    data = resp.json()
    assert "monthly" in data
