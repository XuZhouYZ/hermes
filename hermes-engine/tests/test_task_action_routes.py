import pytest
from httpx import AsyncClient, ASGITransport
from models.task import Task, TaskStatus, TaskPriority
from api.app_factory import create_app


@pytest.fixture
def sample_tasks():
    return [
        Task(id="t1", title="Failed Task", status=TaskStatus.FAILED),
        Task(id="t2", title="Pending Task", status=TaskStatus.PENDING),
        Task(id="t3", title="Completed Task", status=TaskStatus.COMPLETED),
        Task(id="t4", title="In Progress Task", status=TaskStatus.IN_PROGRESS),
    ]


@pytest.fixture
def app(sample_tasks):
    application = create_app(None, None, None, None)
    application.state.tasks = sample_tasks
    return application


@pytest.mark.asyncio
async def test_retry_failed_task(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/t1/retry")
    assert resp.status_code == 200
    body = resp.json()
    assert body["task"]["status"] == "pending"
    assert body["task"]["progress"] == 0.0


@pytest.mark.asyncio
async def test_retry_non_failed_task(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/t2/retry")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_cancel_pending_task(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/t2/cancel")
    assert resp.status_code == 200
    body = resp.json()
    assert body["task"]["status"] == "blocked"


@pytest.mark.asyncio
async def test_cancel_in_progress_task(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/t4/cancel")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_change_priority(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/t2/priority", json={"priority": "high"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["task"]["priority"] == "high"


@pytest.mark.asyncio
async def test_not_found_task(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/nonexistent/retry")
    assert resp.status_code == 404
