# Backend API + Data Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add SQLite persistence layer with SQLAlchemy async, 6 read-only dashboard API endpoints, DBWriter write hooks, and WebSocket real-time push — replacing in-memory `app.state.tasks`.

**Architecture:** Monolith extension — SQLAlchemy async ORM + aiosqlite integrated directly into the existing FastAPI process. 4 DB tables (task_records, agent_snapshots, pipeline_events, api_usage_logs) serve 6 dashboard endpoints. A DBWriter singleton provides typed write methods called from existing event hooks. A new `/ws/dashboard` WebSocket channel pushes real-time updates.

**Tech Stack:** Python 3.12+, SQLAlchemy 2.0 async ORM, aiosqlite, FastAPI, pytest + pytest-asyncio

**Dependencies to add:** `aiosqlite>=0.20.0` (sqlalchemy[asyncio] already in requirements.txt)

---

## File Structure

```
New files:
  db/database.py          — SQLAlchemy async engine + session factory + init_db
  db/models.py            — 4 ORM model classes
  db/crud.py              — DBWriter singleton + dashboard query functions
  api/routes/dashboard_routes.py — 6 GET dashboard endpoints
  tests/test_db_models.py — ORM model CRUD tests
  tests/test_db_writer.py — DBWriter write-method tests
  tests/test_dashboard_api.py — Dashboard endpoint integration tests

Modified files:
  requirements.txt                                        — add aiosqlite
  api/app_factory.py                                      — inject DB, add dashboard router, add startup DB init
  api/routes/task_routes.py                               — from in-memory list → DB queries
  api/routes/ws_routes.py                                 — add /ws/dashboard channel
  pipeline/runner.py:310 (after _publish)                 — add db.save_pipeline_event call
  cloud/router.py (generate_text/image/speech)            — add db.save_api_usage call
  hermes/agent.py (execute)                               — add db.save_task + update_task_status
  ceo/agent.py (execute)                                  — add db.save_task for subtasks
```

---

### Task 1: SQLAlchemy async engine + session factory

**Files:**
- Create: `hermes-engine/db/database.py`
- Modify: `hermes-engine/requirements.txt` (add aiosqlite)
- Create: `hermes-engine/tests/test_db_models.py` (engine smoke test)

- [ ] **Step 1: Add aiosqlite dependency**

Append to `hermes-engine/requirements.txt`:

```
aiosqlite>=0.20.0
```

Run: `cd hermes-engine && uv pip install aiosqlite`
Expected: install succeeds

- [ ] **Step 2: Write the failing test**

```python
# hermes-engine/tests/test_db_models.py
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
```

- [ ] **Step 3: Run test to verify it fails**

Run: `cd hermes-engine && uv run pytest tests/test_db_models.py -v`
Expected: FAIL — "No module named 'db.database'"

- [ ] **Step 4: Implement database.py**

```python
# hermes-engine/db/database.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import text


def get_engine(url: str = "sqlite+aiosqlite:///hermes.db"):
    return create_async_engine(url, echo=False)


def get_session_factory(engine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


async def init_db(engine) -> None:
    from db.models import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
```

- [ ] **Step 5: Run test to verify it passes**

Run: `cd hermes-engine && uv run pytest tests/test_db_models.py -v`
Expected: FAIL — "No module named 'db.models'" (models not created yet — will pass after Task 2)

- [ ] **Step 6: Commit**

```bash
git add hermes-engine/db/database.py hermes-engine/requirements.txt hermes-engine/tests/test_db_models.py
git commit -m "feat: add SQLAlchemy async engine + session factory"
```

---

### Task 2: ORM models — 4 tables

**Files:**
- Create: `hermes-engine/db/models.py`

- [ ] **Step 1: Write the failing test**

Append to `hermes-engine/tests/test_db_models.py`:

```python
import pytest
from db.database import get_engine, get_session_factory, init_db
from db.models import TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog
from sqlalchemy import text


@pytest.mark.asyncio
async def test_task_record_crud():
    engine = get_engine("sqlite+aiosqlite:///:memory:")
    session_factory = get_session_factory(engine)
    await init_db(engine)
    async with session_factory() as session:
        record = TaskRecord(
            id="t-1", title="测试任务", status="pending", priority="normal",
            assigned_to="script_writer", payload="{}", progress=0.0,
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
            id="s-1", agent_id="a-1", agent_name="文案Agent",
            role="script_writer", status="busy", capabilities='["writing"]',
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
            id="e-1", parent_task_id="p-1", event_type="pipeline:start",
            source="runner", target="ceo", payload="{}",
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
            id="u-1", provider="nvidia_nim", model_type="text",
            model_name="llama-3.3", tokens_used=100, success=True, duration_ms=250,
        )
        session.add(log)
        await session.commit()
        fetched = await session.get(ApiUsageLog, "u-1")
        assert fetched.provider == "nvidia_nim"
        assert fetched.duration_ms == 250
    await engine.dispose()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd hermes-engine && uv run pytest tests/test_db_models.py -v`
Expected: FAIL — "No module named 'db.models'"

- [ ] **Step 3: Implement ORM models**

```python
# hermes-engine/db/models.py
from datetime import datetime
from uuid import uuid4

from sqlalchemy import Column, String, Text, Integer, Float, Boolean, DateTime, Index
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def _uuid() -> str:
    return str(uuid4())


class TaskRecord(Base):
    __tablename__ = "task_records"

    id = Column(String, primary_key=True, default=_uuid)
    title = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")
    priority = Column(String, nullable=False, default="normal")
    assigned_to = Column(String, nullable=True)
    parent_task_id = Column(String, nullable=True)
    payload = Column(Text, nullable=False, default="{}")
    progress = Column(Float, nullable=False, default=0.0)
    result = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    deadline = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_task_status_created", "status", "created_at"),
    )


class AgentSnapshot(Base):
    __tablename__ = "agent_snapshots"

    id = Column(String, primary_key=True, default=_uuid)
    agent_id = Column(String, nullable=False)
    agent_name = Column(String, nullable=False)
    role = Column(String, nullable=False)
    status = Column(String, nullable=False, default="idle")
    current_task_id = Column(String, nullable=True)
    capabilities = Column(Text, nullable=False, default="[]")
    snapshot_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_agent_role_snapshot", "role", "snapshot_at"),
    )


class PipelineEvent(Base):
    __tablename__ = "pipeline_events"

    id = Column(String, primary_key=True, default=_uuid)
    parent_task_id = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    source = Column(String, nullable=False)
    target = Column(String, nullable=False)
    payload = Column(Text, nullable=False, default="{}")
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow)

    __table_args__ = (
        Index("ix_pipeline_parent_type", "parent_task_id", "event_type"),
    )


class ApiUsageLog(Base):
    __tablename__ = "api_usage_logs"

    id = Column(String, primary_key=True, default=_uuid)
    provider = Column(String, nullable=False)
    model_type = Column(String, nullable=False)
    model_name = Column(String, nullable=False)
    tokens_used = Column(Integer, nullable=False, default=0)
    success = Column(Boolean, nullable=False, default=True)
    called_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    error_msg = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=False, default=0)

    __table_args__ = (
        Index("ix_usage_provider_called", "provider", "called_at"),
    )
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd hermes-engine && uv run pytest tests/test_db_models.py -v`
Expected: 6 PASS

- [ ] **Step 5: Commit**

```bash
git add hermes-engine/db/models.py hermes-engine/tests/test_db_models.py
git commit -m "feat: add 4 ORM models (TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog)"
```

---

### Task 3: DBWriter singleton + CRUD queries

**Files:**
- Create: `hermes-engine/db/crud.py`
- Create: `hermes-engine/tests/test_db_writer.py`

- [ ] **Step 1: Write the failing test**

```python
# hermes-engine/tests/test_db_writer.py
import pytest
from db.database import get_engine, get_session_factory, init_db
from db.crud import DBWriter
from db.models import TaskRecord, PipelineEvent, ApiUsageLog, AgentSnapshot
from models.task import Task
from models.message import Message, EventType


@pytest.fixture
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
        source="runner", target="ceo",
        payload={"parent_task_id": "p-1"},
    )
    await writer.save_pipeline_event(msg)
    async with sf() as session:
        from sqlalchemy import select
        result = await session.execute(select(PipelineEvent).where(PipelineEvent.parent_task_id == "p-1"))
        events = result.scalars().all()
        assert len(events) == 1
        assert events[0].event_type == "pipeline:start"


@pytest.mark.asyncio
async def test_save_api_usage(db):
    writer, sf = db
    await writer.save_api_usage(
        provider="deepseek", model_type="text",
        model_name="deepseek-chat", tokens_used=50,
        success=True, duration_ms=120,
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
        AgentInfo(name="文案Agent", role=AgentRole.SCRIPT_WRITER, status=AgentStatus.BUSY, capabilities=["writing"]),
        AgentInfo(name="配音Agent", role=AgentRole.VOICE, status=AgentStatus.IDLE, capabilities=["tts"]),
    ]
    await writer.save_agent_snapshot(agents)
    async with sf() as session:
        from sqlalchemy import select
        result = await session.execute(select(AgentSnapshot).order_by(AgentSnapshot.agent_name))
        snaps = result.scalars().all()
        assert len(snaps) == 2
        assert snaps[0].agent_name == "文案Agent"
        assert snaps[0].status == "busy"
        assert snaps[1].agent_name == "配音Agent"
        assert snaps[1].status == "idle"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd hermes-engine && uv run pytest tests/test_db_writer.py -v`
Expected: FAIL — "No module named 'db.crud'"

- [ ] **Step 3: Implement DBWriter**

```python
# hermes-engine/db/crud.py
import json
import logging
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from db.models import TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog

logger = logging.getLogger(__name__)


class DBWriter:
    """Unified write entry point for all DB persistence."""

    def __init__(self, session_factory: async_sessionmaker) -> None:
        self._sf = session_factory

    async def save_task(self, task) -> None:
        async with self._sf() as session:
            existing = await session.get(TaskRecord, task.id)
            if existing:
                existing.status = task.status.value if hasattr(task.status, "value") else str(task.status)
                existing.progress = task.progress
                existing.title = task.title
                existing.result = task.result
            existing.error_message = task.error_message
                if task.status.value if hasattr(task.status, "value") else str(task.status) == "completed":
                    existing.completed_at = datetime.utcnow()
            else:
                record = TaskRecord(
                    id=task.id,
                    title=task.title,
                    status=task.status.value if hasattr(task.status, "value") else str(task.status),
                    priority=task.priority.value if hasattr(task.priority, "value") else str(task.priority),
                    assigned_to=task.assigned_to,
                    parent_task_id=task.parent_task_id,
                    payload=json.dumps(task.payload) if isinstance(task.payload, dict) else str(task.payload or "{}"),
                    progress=task.progress,
                    result=task.result,
                    error_message=task.error_message,
                    created_at=task.created_at,
                    started_at=task.started_at,
                    completed_at=task.completed_at,
                    deadline=task.deadline,
                )
                session.add(record)
            await session.commit()

    async def update_task_status(self, task_id: str, status: str, progress: float = 0.0) -> None:
        async with self._sf() as session:
            record = await session.get(TaskRecord, task_id)
            if record is None:
                return
            record.status = status
            record.progress = progress
            if status in ("completed", "failed"):
                record.completed_at = datetime.utcnow()
            if status == "in_progress" and record.started_at is None:
                record.started_at = datetime.utcnow()
            await session.commit()

    async def save_pipeline_event(self, msg) -> None:
        async with self._sf() as session:
            event = PipelineEvent(
                parent_task_id=msg.payload.get("parent_task_id", ""),
                event_type=msg.event_type.value if hasattr(msg.event_type, "value") else str(msg.event_type),
                source=msg.source,
                target=msg.target,
                payload=json.dumps(msg.payload, default=str),
                timestamp=msg.timestamp or datetime.utcnow(),
            )
            session.add(event)
            await session.commit()

    async def save_api_usage(
        self,
        provider: str,
        model_type: str,
        model_name: str,
        tokens_used: int = 0,
        success: bool = True,
        duration_ms: int = 0,
        error: str = "",
    ) -> None:
        async with self._sf() as session:
            log = ApiUsageLog(
                provider=provider,
                model_type=model_type,
                model_name=model_name,
                tokens_used=tokens_used,
                success=success,
                duration_ms=duration_ms,
                error_msg=error if error else None,
            )
            session.add(log)
            await session.commit()

    async def save_agent_snapshot(self, agents: list) -> None:
        async with self._sf() as session:
            for agent_info in agents:
                snap = AgentSnapshot(
                    agent_id=agent_info.id,
                    agent_name=agent_info.name,
                    role=agent_info.role.value if hasattr(agent_info.role, "value") else str(agent_info.role),
                    status=agent_info.status.value if hasattr(agent_info.status, "value") else str(agent_info.status),
                    current_task_id=agent_info.current_task_id,
                    capabilities=json.dumps(agent_info.capabilities),
                )
                session.add(snap)
            await session.commit()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd hermes-engine && uv run pytest tests/test_db_writer.py -v`
Expected: 6 PASS

- [ ] **Step 5: Run full test suite to check for regressions**

Run: `cd hermes-engine && uv run pytest tests/ -v`
Expected: all tests PASS

- [ ] **Step 6: Commit**

```bash
git add hermes-engine/db/crud.py hermes-engine/tests/test_db_writer.py
git commit -m "feat: add DBWriter singleton with save_task, save_pipeline_event, save_api_usage, save_agent_snapshot"
```

---

### Task 4: Wire DB into app_factory + migrate task_routes

**Files:**
- Modify: `hermes-engine/api/app_factory.py`
- Modify: `hermes-engine/api/routes/task_routes.py`
- Modify: `hermes-engine/api/server.py`

- [ ] **Step 1: Update app_factory.py to create DB engine and DBWriter**

Replace the entire contents of `hermes-engine/api/app_factory.py` with:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from bus.redis_bus import RedisBus
from db.database import get_engine, get_session_factory, init_db
from db.crud import DBWriter


def create_app(hermes_agent, ceo_agent, agent_registry, router=None):
    app = FastAPI(title="Hermes Swarm Engine", version="0.1.0")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.state.hermes = hermes_agent
    app.state.ceo = ceo_agent
    app.state.registry = agent_registry
    app.state.bus = RedisBus()
    app.state.router = router

    # DB layer
    engine = get_engine()
    session_factory = get_session_factory(engine)
    db_writer = DBWriter(session_factory)
    app.state.db_engine = engine
    app.state.db_session_factory = session_factory
    app.state.db_writer = db_writer

    @app.on_event("startup")
    async def startup():
        await init_db(engine)
        await app.state.bus.connect()

    @app.on_event("shutdown")
    async def shutdown():
        await app.state.bus.close()
        await engine.dispose()

    from api.routes.hermes_routes import router as hermes_router
    from api.routes.task_routes import router as task_router
    from api.routes.ws_routes import router as ws_router
    from api.routes.dashboard_routes import router as dashboard_router

    app.include_router(hermes_router)
    app.include_router(task_router)
    app.include_router(ws_router)
    app.include_router(dashboard_router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "0.1.0"}

    return app
```

- [ ] **Step 2: Migrate task_routes.py from in-memory to DB**

Replace the entire contents of `hermes-engine/api/routes/task_routes.py` with:

```python
from fastapi import APIRouter, Request, Query
from sqlalchemy import select

from db.models import TaskRecord

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("")
async def list_tasks(
    request: Request,
    status: str | None = Query(default=None),
    assigned_to: str | None = Query(default=None),
    limit: int = Query(default=50, le=200),
):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = select(TaskRecord).order_by(TaskRecord.created_at.desc()).limit(limit)
        if status:
            stmt = stmt.where(TaskRecord.status == status)
        if assigned_to:
            stmt = stmt.where(TaskRecord.assigned_to == assigned_to)
        result = await session.execute(stmt)
        records = result.scalars().all()
        def _to_dict(r):
            return {c.name: getattr(r, c.name) for c in r.__table__.columns}
        return {"tasks": [_to_dict(r) for r in records]}


@router.get("/{task_id}")
async def get_task(task_id: str, request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        record = await session.get(TaskRecord, task_id)
        if record is None:
            return {"error": "not found"}
        def _to_dict(r):
            return {c.name: getattr(r, c.name) for c in r.__table__.columns}
        return {"task": _to_dict(record)}
```

- [ ] **Step 3: Remove `app.state.tasks` list from server startup**

In `hermes-engine/api/app_factory.py`, confirm the line `app.state.tasks: list = []` has been removed (it was in the old version and is not in the new version from Step 1).

- [ ] **Step 4: Verify no import errors**

Run: `cd hermes-engine && uv run python -c "from api.app_factory import create_app; print('OK')"`
Expected: "OK"

- [ ] **Step 5: Run existing tests for regressions**

Run: `cd hermes-engine && uv run pytest tests/ -v --ignore=tests/test_dashboard_api.py`
Expected: all existing tests PASS (dashboard_routes not created yet, so ignore that test file if it exists)

- [ ] **Step 6: Commit**

```bash
git add hermes-engine/api/app_factory.py hermes-engine/api/routes/task_routes.py
git commit -m "feat: wire DB into app_factory, migrate task_routes from in-memory to DB queries"
```

---

### Task 5: Dashboard API endpoints

**Files:**
- Create: `hermes-engine/api/routes/dashboard_routes.py`
- Create: `hermes-engine/tests/test_dashboard_api.py`

- [ ] **Step 1: Write the failing test**

```python
# hermes-engine/tests/test_dashboard_api.py
import pytest
from httpx import AsyncClient, ASGITransport
from db.database import get_engine, get_session_factory, init_db
from db.crud import DBWriter
from db.models import TaskRecord, ApiUsageLog
from models.task import Task


@pytest.fixture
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
    await db_writer.save_api_usage("nvidia_nim", "text", "llama-3.3", tokens_used=100, success=True, duration_ms=200)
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
    await db_writer.save_api_usage("deepseek", "text", "deepseek-chat", tokens_used=500, success=True, duration_ms=100)
    transport = ASGITransport(app=application)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/dashboard/cost")
        assert resp.status_code == 200
        data = resp.json()
        assert "monthly" in data
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd hermes-engine && uv run pytest tests/test_dashboard_api.py -v`
Expected: FAIL — "No module named 'api.routes.dashboard_routes'"

- [ ] **Step 3: Implement dashboard_routes.py**

```python
# hermes-engine/api/routes/dashboard_routes.py
from fastapi import APIRouter, Request
from sqlalchemy import select, func, desc

from db.models import TaskRecord, AgentSnapshot, PipelineEvent, ApiUsageLog

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Provider pricing constants (USD per 1K tokens)
PRICING = {
    "nvidia_nim": 0.0,
    "deepseek": 0.0014,
    "tongyi": 0.004,
    "zhipu": 0.001,
    "volcengine_tts": 0.01,
    "azure_tts": 0.016,
}


@router.get("/tasks/summary")
async def tasks_summary(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        total_result = await session.execute(select(func.count()).select_from(TaskRecord))
        total = total_result.scalar() or 0

        status_result = await session.execute(
            select(TaskRecord.status, func.count()).group_by(TaskRecord.status)
        )
        by_status = {row[0]: row[1] for row in status_result}

        return {"total": total, "by_status": by_status, "daily_trend": []}


@router.get("/agents")
async def agents_status(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        sub = select(
            AgentSnapshot.agent_id,
            AgentSnapshot.agent_name,
            AgentSnapshot.role,
            AgentSnapshot.status,
            AgentSnapshot.current_task_id,
            AgentSnapshot.capabilities,
            func.row_number().over(
                partition_by=AgentSnapshot.agent_id,
                order_by=desc(AgentSnapshot.snapshot_at),
            ).label("rn"),
        ).subquery()

        stmt = select(
            sub.c.agent_name, sub.c.role, sub.c.status,
            sub.c.current_task_id, sub.c.capabilities,
        ).where(sub.c.rn == 1)

        result = await session.execute(stmt)
        agents = [
            {
                "name": row[0], "role": row[1], "status": row[2],
                "current_task_id": row[3], "capabilities": row[4],
            }
            for row in result
        ]
        return {"agents": agents}


@router.get("/pipelines/{task_id}")
async def pipeline_detail(task_id: str, request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = (
            select(PipelineEvent)
            .where(PipelineEvent.parent_task_id == task_id)
            .order_by(PipelineEvent.timestamp)
        )
        result = await session.execute(stmt)
        events = [
            {
                "event_type": e.event_type,
                "source": e.source,
                "target": e.target,
                "payload": e.payload,
                "timestamp": str(e.timestamp),
            }
            for e in result.scalars().all()
        ]
        return {"task_id": task_id, "events": events}


@router.get("/api-usage")
async def api_usage(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = select(
            ApiUsageLog.provider,
            func.count().label("calls"),
            func.sum(ApiUsageLog.success).label("successes"),
            func.sum(ApiUsageLog.tokens_used).label("total_tokens"),
        ).group_by(ApiUsageLog.provider)

        result = await session.execute(stmt)
        providers = []
        for row in result:
            calls = row[1] or 0
            successes = row[2] or 0
            providers.append({
                "name": row[0],
                "calls": calls,
                "success_rate": round(successes / calls * 100, 1) if calls else 0,
                "total_tokens": row[3] or 0,
            })
        return {"providers": providers}


@router.get("/alerts")
async def alerts(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        failed_tasks = await session.execute(
            select(TaskRecord).where(TaskRecord.status == "failed").order_by(desc(TaskRecord.created_at)).limit(20)
        )
        escalations = await session.execute(
            select(PipelineEvent)
            .where(PipelineEvent.event_type == "runner:escalate")
            .order_by(desc(PipelineEvent.timestamp))
            .limit(20)
        )
        alerts = []
        for t in failed_tasks.scalars().all():
            alerts.append({"type": "task_failed", "task_id": t.id, "message": t.error_message or "Task failed", "timestamp": str(t.created_at)})
        for e in escalations.scalars().all():
            alerts.append({"type": "escalate", "task_id": e.parent_task_id, "message": e.payload, "timestamp": str(e.timestamp)})
        return {"alerts": alerts}


@router.get("/cost")
async def cost(request: Request):
    sf = request.app.state.db_session_factory
    async with sf() as session:
        stmt = select(
            ApiUsageLog.provider,
            func.count().label("calls"),
            func.sum(ApiUsageLog.tokens_used).label("total_tokens"),
        ).group_by(ApiUsageLog.provider)
        result = await session.execute(stmt)
        monthly = []
        for row in result:
            provider = row[0]
            tokens = row[2] or 0
            rate = PRICING.get(provider, 0.0)
            monthly.append({
                "provider": provider,
                "calls": row[1] or 0,
                "tokens": tokens,
                "estimated_cost": round(tokens / 1000 * rate, 4),
            })
        return {"monthly": monthly}
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd hermes-engine && uv run pytest tests/test_dashboard_api.py -v`
Expected: 6 PASS

- [ ] **Step 5: Commit**

```bash
git add hermes-engine/api/routes/dashboard_routes.py hermes-engine/tests/test_dashboard_api.py
git commit -m "feat: add 6 dashboard API endpoints (tasks/summary, agents, pipelines, api-usage, alerts, cost)"
```

---

### Task 6: WebSocket /ws/dashboard channel

**Files:**
- Modify: `hermes-engine/api/routes/ws_routes.py`

- [ ] **Step 1: Add dashboard ConnectionManager and endpoint**

Replace the entire contents of `hermes-engine/api/routes/ws_routes.py` with:

```python
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import json

router = APIRouter(prefix="/ws", tags=["websocket"])


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active_connections.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active_connections:
            self.active_connections.remove(ws)

    async def broadcast(self, message: dict):
        for conn in self.active_connections:
            try:
                await conn.send_text(json.dumps(message, default=str))
            except Exception:
                pass


manager = ConnectionManager()
dashboard_manager = ConnectionManager()


@router.websocket("")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            await ws.send_text('{"echo": "' + data + '"}')
    except WebSocketDisconnect:
        manager.disconnect(ws)


@router.websocket("/dashboard")
async def dashboard_websocket(ws: WebSocket):
    await dashboard_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        dashboard_manager.disconnect(ws)
```

- [ ] **Step 2: Verify no import errors**

Run: `cd hermes-engine && uv run python -c "from api.routes.ws_routes import router, dashboard_manager; print('OK')"`
Expected: "OK"

- [ ] **Step 3: Commit**

```bash
git add hermes-engine/api/routes/ws_routes.py
git commit -m "feat: add /ws/dashboard WebSocket channel with ConnectionManager"
```

---

### Task 7: Wire DBWriter into existing event hooks

**Files:**
- Modify: `hermes-engine/pipeline/runner.py` (add DB write after _publish)
- Modify: `hermes-engine/cloud/router.py` (add DB write after generate calls)
- Modify: `hermes-engine/hermes/agent.py` (add DB write on task create/complete)
- Modify: `hermes-engine/ceo/agent.py` (add DB write on subtask create)

- [ ] **Step 1: Add `_db` attribute to PipelineRunner**

In `hermes-engine/pipeline/runner.py`, modify `__init__` to accept an optional `db_writer`:

```python
def __init__(self, config: PipelineConfig | None = None, db_writer=None) -> None:
    self.config = config or PipelineConfig()
    self._bus = None
    self._db = db_writer
    self._active_pipelines: dict[str, PipelineStatus] = {}
    self._subtask_map: dict[str, str] = {}
    self._last_heartbeat: dict[str, datetime] = {}
    self._urge_counts: dict[str, int] = {}
```

Add a `set_db` method after `set_bus`:

```python
def set_db(self, db_writer) -> None:
    self._db = db_writer
```

In `_publish`, add DB write after the bus publish:

```python
async def _publish(self, msg: Message) -> None:
    if self._bus is not None:
        await self._bus.publish(msg)
    if self._db is not None:
        await self._db.save_pipeline_event(msg)
    logger.info("PipelineRunner published %s → %s", msg.event_type.value, msg.target)
```

- [ ] **Step 2: Add `_db` attribute to ModelRouter**

In `hermes-engine/cloud/router.py`, modify `__init__`:

```python
def __init__(self, db_writer=None) -> None:
    self._text_providers: list[BaseProvider] = []
    self._image_providers: list[BaseProvider] = []
    self._speech_providers: list[BaseProvider] = []
    self._db = db_writer
```

Add `set_db` method:

```python
def set_db(self, db_writer) -> None:
    self._db = db_writer
```

Modify `generate_text` to log usage:

```python
async def generate_text(self, request: TextRequest) -> TextResult:
    import time
    start = time.monotonic()
    for p in self._text_providers:
        if await p.health_check():
            logger.info("ModelRouter: text -> %s", p.provider_name)
            try:
                result = await p.generate_text(request)
                if self._db:
                    await self._db.save_api_usage(
                        provider=p.provider_name, model_type="text",
                        model_name=result.model, tokens_used=result.tokens_used,
                        success=True, duration_ms=int((time.monotonic() - start) * 1000),
                    )
                return result
            except Exception as e:
                if self._db:
                    await self._db.save_api_usage(
                        provider=p.provider_name, model_type="text",
                        model_name="unknown", success=False,
                        duration_ms=int((time.monotonic() - start) * 1000),
                        error=str(e),
                    )
                raise
    raise RuntimeError("No text provider available")
```

Apply the same pattern to `generate_image` (model_type="image") and `generate_speech` (model_type="speech").

- [ ] **Step 3: Add `_db` attribute to HermesAgent**

In `hermes-engine/hermes/agent.py`, add to `__init__`:

```python
self._db = None
```

Add `set_db` method:

```python
def set_db(self, db_writer) -> None:
    self._db = db_writer
```

In the `execute` method, after creating/updating the task, add:

```python
if self._db:
    await self._db.save_task(task)
```

After completion logic, add:

```python
if self._db:
    await self._db.update_task_status(task.id, "completed" if result["mode"] == "auto" else "pending_user_action")
```

- [ ] **Step 4: Add `_db` attribute to CEOAgent**

In `hermes-engine/ceo/agent.py`, add to `__init__`:

```python
self._db = None
```

Add `set_db` method:

```python
def set_db(self, db_writer) -> None:
    self._db = db_writer
    self.runner.set_db(db_writer)
```

In `execute`, after creating subtasks:

```python
if self._db:
    for st in subtasks:
        await self._db.save_task(st)
```

- [ ] **Step 5: Wire DB into server.py startup**

In `hermes-engine/api/server.py`, after creating the app, inject the DB writer:

```python
def create_full_app():
    hermes = HermesAgent()
    ceo = CEOAgent()
    registry = AgentRegistry()
    registry.register(ScriptWriterAgent())
    registry.register(CreativeAgent())
    registry.register(DesignerAgent())
    registry.register(VoiceAgent())
    registry.register(EditorAgent())
    registry.register(PublisherAgent())
    registry.register(DataAnalystAgent())
    registry.register(ProjectManagerAgent())
    registry.register(DeveloperAgent())
    registry.register(GeneralistAgent())
    router = create_router()
    app = create_app(hermes, ceo, registry, router)

    # Wire DB writer into agents and router
    db_writer = app.state.db_writer
    hermes.set_db(db_writer)
    ceo.set_db(db_writer)
    router.set_db(db_writer)

    return app
```

- [ ] **Step 6: Run full test suite**

Run: `cd hermes-engine && uv run pytest tests/ -v`
Expected: all tests PASS (existing tests don't set db, so `_db` remains None and all existing paths are unaffected)

- [ ] **Step 7: Commit**

```bash
git add hermes-engine/pipeline/runner.py hermes-engine/cloud/router.py hermes-engine/hermes/agent.py hermes-engine/ceo/agent.py hermes-engine/api/server.py
git commit -m "feat: wire DBWriter into PipelineRunner, ModelRouter, HermesAgent, CEOAgent"
```

---

### Task 8: Agent snapshot background coroutine

**Files:**
- Modify: `hermes-engine/api/app_factory.py` (add background task)

- [ ] **Step 1: Add background snapshot coroutine to app_factory**

In `hermes-engine/api/app_factory.py`, add the snapshot coroutine and start it on startup. Add after the `init_db(engine)` line inside the `startup` function:

```python
import asyncio

async def _snapshot_loop():
    while True:
        await asyncio.sleep(30)
        db_writer = app.state.db_writer
        registry = app.state.registry
        hermes = app.state.hermes
        ceo = app.state.ceo
        if db_writer and registry:
            agents = [
                hermes.info, ceo.info,
                *[a.info for a in registry.list_all()],
            ]
            await db_writer.save_agent_snapshot(agents)

@app.on_event("startup")
async def startup():
    await init_db(engine)
    await app.state.bus.connect()
    asyncio.create_task(_snapshot_loop())
```

- [ ] **Step 2: Verify no import errors**

Run: `cd hermes-engine && uv run python -c "from api.server import app; print('OK')"`
Expected: "OK"

- [ ] **Step 3: Commit**

```bash
git add hermes-engine/api/app_factory.py
git commit -m "feat: add 30s agent snapshot background coroutine"
```

---

### Task 9: Wire dashboard WebSocket push

**Files:**
- Modify: `hermes-engine/db/crud.py` (add dashboard_manager broadcast after writes)

- [ ] **Step 1: Add WebSocket broadcast to DBWriter**

In `hermes-engine/db/crud.py`, add an optional `ws_manager` to DBWriter:

```python
class DBWriter:
    def __init__(self, session_factory: async_sessionmaker, ws_manager=None) -> None:
        self._sf = session_factory
        self._ws = ws_manager

    def set_ws_manager(self, ws_manager) -> None:
        self._ws = ws_manager
```

Add a helper method:

```python
async def _broadcast(self, msg_type: str, data: dict) -> None:
    if self._ws:
        await self._ws.broadcast({"type": msg_type, **data})
```

Call `_broadcast` inside `update_task_status`:

```python
await self._broadcast("task_update", {"task_id": task_id, "status": status, "progress": progress})
```

Call `_broadcast` inside `save_pipeline_event`:

```python
await self._broadcast("pipeline_event", {
    "parent_task_id": msg.payload.get("parent_task_id", ""),
    "event_type": msg.event_type.value if hasattr(msg.event_type, "value") else str(msg.event_type),
    "source": msg.source,
})
```

Call `_broadcast` inside `save_agent_snapshot` (after loop):

```python
await self._broadcast("agent_status", {
    "agents": [{"name": a.name, "status": a.status.value if hasattr(a.status, "value") else str(a.status)} for a in agents]
})
```

Call `_broadcast` inside `save_api_usage` when `success=False`:

```python
if not success:
    await self._broadcast("alert", {"alert_type": "api_failure", "message": f"{provider} {model_name} failed: {error}"})
```

- [ ] **Step 2: Wire the dashboard_manager into DBWriter in app_factory**

In `hermes-engine/api/app_factory.py`, after creating the dashboard_router import, add:

```python
from api.routes.ws_routes import dashboard_manager

db_writer = DBWriter(session_factory, ws_manager=dashboard_manager)
```

- [ ] **Step 3: Run full test suite**

Run: `cd hermes-engine && uv run pytest tests/ -v`
Expected: all tests PASS

- [ ] **Step 4: Commit**

```bash
git add hermes-engine/db/crud.py hermes-engine/api/app_factory.py
git commit -m "feat: wire dashboard WebSocket push into DBWriter (task_update, pipeline_event, agent_status, alert)"
```

---

### Task 10: Final integration test + regression check

**Files:**
- Modify: `hermes-engine/tests/test_integration.py` (add DB integration tests)

- [ ] **Step 1: Add DB integration test**

Append to `hermes-engine/tests/test_integration.py`:

```python
@pytest.mark.asyncio
async def test_task_persisted_to_db():
    """Verify that creating a task via Hermes writes to DB."""
    from db.database import get_engine, get_session_factory, init_db
    from db.crud import DBWriter
    from db.models import TaskRecord
    from sqlalchemy import select

    engine = get_engine("sqlite+aiosqlite:///:memory:")
    sf = get_session_factory(engine)
    await init_db(engine)
    db = DBWriter(sf)

    bus = FakeBus()
    hermes = HermesAgent()
    hermes.set_bus(bus)
    hermes.set_db(db)

    task = hermes.handle_user_command("制作Docker视频")
    await hermes.execute(task)

    async with sf() as session:
        result = await session.execute(select(TaskRecord).where(TaskRecord.id == task.id))
        record = result.scalar_one_or_none()
        assert record is not None
        assert record.title == "制作Docker视频"

    await engine.dispose()


@pytest.mark.asyncio
async def test_pipeline_event_persisted():
    """Verify that pipeline events are written to DB."""
    from db.database import get_engine, get_session_factory, init_db
    from db.crud import DBWriter
    from db.models import PipelineEvent
    from sqlalchemy import select

    engine = get_engine("sqlite+aiosqlite:///:memory:")
    sf = get_session_factory(engine)
    await init_db(engine)
    db = DBWriter(sf)

    bus = FakeBus()
    ceo = CEOAgent()
    ceo.set_bus(bus)
    ceo.set_db(db)

    task = Task(title="集成测试视频")
    await ceo.execute(task)

    async with sf() as session:
        result = await session.execute(
            select(PipelineEvent).where(PipelineEvent.parent_task_id == task.id)
        )
        events = result.scalars().all()
        assert len(events) >= 1

    await engine.dispose()
```

- [ ] **Step 2: Run the new integration tests**

Run: `cd hermes-engine && uv run pytest tests/test_integration.py::test_task_persisted_to_db tests/test_integration.py::test_pipeline_event_persisted -v`
Expected: 2 PASS

- [ ] **Step 3: Run full test suite**

Run: `cd hermes-engine && uv run pytest tests/ -v`
Expected: all tests PASS

- [ ] **Step 4: Commit**

```bash
git add hermes-engine/tests/test_integration.py
git commit -m "test: add DB persistence integration tests (task + pipeline_event)"
```
