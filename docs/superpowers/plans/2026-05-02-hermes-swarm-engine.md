# Hermes 蜂群引擎核心 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建 Hermes 蜂群引擎核心 — 三层多Agent协作框架（Hermes → CEO → 10子Agent），支持事件驱动消息总线、进度督促、自动/手动模式切换。

**Architecture:** Python FastAPI 后端 + Redis Pub/Sub 消息总线 + Celery Worker 承载 Agent，每个子Agent 是独立Worker，通过统一消息协议通信，WebSocket 实时推送到前端。

**Tech Stack:** Python 3.12, FastAPI, Redis, Celery, PostgreSQL, Pydantic, pytest, asyncpg

---

### Task 1: 项目脚手架搭建

**Files:**
- Create: `hermes-engine/requirements.txt`
- Create: `hermes-engine/docker-compose.yml`
- Create: `hermes-engine/hermes/__init__.py`
- Create: `hermes-engine/ceo/__init__.py`
- Create: `hermes-engine/swarm/__init__.py`
- Create: `hermes-engine/swarm/roles/__init__.py`
- Create: `hermes-engine/bus/__init__.py`
- Create: `hermes-engine/api/__init__.py`
- Create: `hermes-engine/api/routes/__init__.py`
- Create: `hermes-engine/models/__init__.py`
- Create: `hermes-engine/db/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
fastapi==0.115.6
uvicorn[standard]==0.34.0
redis==5.2.1
celery[redis]==5.4.0
pydantic==2.10.4
pydantic-settings==2.7.1
asyncpg==0.30.0
sqlalchemy[asyncio]==2.0.36
alembic==1.14.1
python-dotenv==1.0.1
pytest==8.3.4
pytest-asyncio==0.25.0
httpx==0.28.1
```

- [ ] **Step 2: 创建 docker-compose.yml**

```yaml
version: "3.9"
services:
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
    restart: unless-stopped

  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: hermes
      POSTGRES_USER: hermes
      POSTGRES_PASSWORD: hermes_dev
    ports: ["5432:5432"]
    volumes:
      - pgdata:/var/lib/postgresql/data
    restart: unless-stopped

  api:
    build: .
    command: uvicorn api.server:app --host 0.0.0.0 --port 8000 --reload
    ports: ["8000:8000"]
    depends_on: [redis, postgres]
    environment:
      REDIS_URL: redis://redis:6379/0
      DATABASE_URL: postgresql+asyncpg://hermes:hermes_dev@postgres:5432/hermes
    volumes: [".:/app"]
    restart: unless-stopped

volumes:
  pgdata:
```

- [ ] **Step 3: 创建所有 __init__.py 文件**

- [ ] **Step 4: 提交**

```bash
git add hermes-engine/
git commit -m "chore: scaffold hermes-engine project structure"
```

---

### Task 2: 数据模型定义

**Files:**
- Create: `hermes-engine/models/task.py`
- Create: `hermes-engine/models/agent.py`
- Create: `hermes-engine/models/message.py`
- Create: `hermes-engine/models/__init__.py`
- Create: `hermes-engine/tests/test_models.py`

- [ ] **Step 1: 编写数据模型测试**

```python
# tests/test_models.py
import pytest
from datetime import datetime
from enum import Enum
from models.task import Task, TaskStatus, TaskPriority
from models.agent import AgentInfo, AgentRole, AgentStatus
from models.message import Message, EventType

def test_task_creation_defaults():
    task = Task(title="测试任务", description="写一段运维文案")
    assert task.title == "测试任务"
    assert task.status == TaskStatus.PENDING
    assert task.priority == TaskPriority.NORMAL
    assert task.progress == 0.0

def test_task_status_flow():
    task = Task(title="测试")
    assert task.status == TaskStatus.PENDING
    task.status = TaskStatus.IN_PROGRESS
    assert task.status == TaskStatus.IN_PROGRESS
    task.status = TaskStatus.COMPLETED
    assert task.completed_at is not None

def test_agent_info_defaults():
    agent = AgentInfo(name="文案Agent", role=AgentRole.SCRIPT_WRITER)
    assert agent.role == AgentRole.SCRIPT_WRITER
    assert agent.status == AgentStatus.IDLE

def test_message_serialization():
    msg = Message(
        event_type=EventType.TASK_ASSIGN,
        source="ceo",
        target="script_writer",
        payload={"task_id": "t1", "content": "写一段Docker运维文案"}
    )
    data = msg.model_dump_json()
    restored = Message.model_validate_json(data)
    assert restored.event_type == EventType.TASK_ASSIGN
    assert restored.source == "ceo"
    assert restored.payload["task_id"] == "t1"
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_models.py -v
```
预期: FAIL — ModuleNotFoundError

- [ ] **Step 3: 实现 task.py**

```python
# models/task.py
from datetime import datetime
from enum import Enum
from uuid import uuid4
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskPriority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4())[:8])
    title: str
    description: str = ""
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.NORMAL
    progress: float = Field(default=0.0, ge=0.0, le=100.0)
    assigned_to: str | None = None
    parent_task_id: str | None = None
    deadline: datetime | None = None
    result: dict | None = None
    error_message: str | None = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
```

- [ ] **Step 4: 实现 agent.py**

```python
# models/agent.py
from enum import Enum
from uuid import uuid4
from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    HERMES = "hermes"
    CEO = "ceo"
    SCRIPT_WRITER = "script_writer"
    CREATIVE = "creative"
    DESIGNER = "designer"
    VOICE = "voice"
    EDITOR = "editor"
    PUBLISHER = "publisher"
    DATA_ANALYST = "data_analyst"
    PROJECT_MANAGER = "project_manager"
    DEVELOPER = "developer"
    GENERALIST = "generalist"


class AgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    BLOCKED = "blocked"
    OFFLINE = "offline"


class AgentInfo(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4())[:8])
    name: str
    role: AgentRole
    status: AgentStatus = AgentStatus.IDLE
    capabilities: list[str] = Field(default_factory=list)
    current_task_id: str | None = None
```

- [ ] **Step 5: 实现 message.py**

```python
# models/message.py
from datetime import datetime
from enum import Enum
from uuid import uuid4
from pydantic import BaseModel, Field


class EventType(str, Enum):
    HERMES_COMMAND = "hermes:command"
    HERMES_TASK_CREATE = "hermes:task_create"
    HERMES_URGE = "hermes:urge"
    CEO_PLAN = "ceo:plan"
    CEO_PROGRESS = "ceo:progress"
    TASK_ASSIGN = "task:assign"
    TASK_PROGRESS = "task:progress"
    TASK_COMPLETE = "task:complete"
    TASK_BLOCKED = "task:blocked"
    TASK_TIMEOUT = "task:timeout"
    BUS_BROADCAST = "bus:broadcast"


class Message(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4())[:8])
    event_type: EventType
    source: str
    target: str
    payload: dict = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
```

- [ ] **Step 6: 更新 models/__init__.py**

```python
from models.task import Task, TaskStatus, TaskPriority
from models.agent import AgentInfo, AgentRole, AgentStatus
from models.message import Message, EventType

__all__ = [
    "Task", "TaskStatus", "TaskPriority",
    "AgentInfo", "AgentRole", "AgentStatus",
    "Message", "EventType",
]
```

- [ ] **Step 7: 运行测试验证通过**

```bash
cd hermes-engine && python -m pytest tests/test_models.py -v
```
预期: 全部 PASS

- [ ] **Step 8: 提交**

```bash
git add hermes-engine/models/ hermes-engine/tests/test_models.py
git commit -m "feat: add Task, AgentInfo, Message data models"
```

---

### Task 3: Redis 消息总线

**Files:**
- Create: `hermes-engine/bus/events.py`
- Create: `hermes-engine/bus/protocol.py`
- Create: `hermes-engine/bus/redis_bus.py`
- Create: `hermes-engine/tests/test_bus.py`
- Create: `hermes-engine/.env`

- [ ] **Step 1: 编写消息总线测试**

```python
# tests/test_bus.py
import pytest
from models.message import Message, EventType
from bus.redis_bus import RedisBus


class FakeRedis:
    def __init__(self):
        self.published = []
        self.channels = {}

    async def publish(self, channel: str, message: str):
        self.published.append((channel, message))

    async def subscribe(self, channel: str):
        pass

    async def get_message(self, *args, **kwargs):
        return None

    async def close(self):
        pass


@pytest.mark.asyncio
async def test_bus_publish_single():
    bus = RedisBus.__new__(RedisBus)
    bus.redis = FakeRedis()
    bus.ready = True

    msg = Message(
        event_type=EventType.TASK_ASSIGN,
        source="ceo",
        target="script_writer",
        payload={"task_id": "t1"}
    )
    await bus.publish(msg)
    assert len(bus.redis.published) == 2
    channels = {c for c, _ in bus.redis.published}
    assert "hermes:all" in channels
    assert "hermes:agent:script_writer" in channels


@pytest.mark.asyncio
async def test_bus_publish_without_target():
    bus = RedisBus.__new__(RedisBus)
    bus.redis = FakeRedis()
    bus.ready = True

    msg = Message(
        event_type=EventType.TASK_PROGRESS,
        source="script_writer",
        target="",
        payload={"pct": 50}
    )
    await bus.publish(msg)
    assert len(bus.redis.published) == 1
    assert bus.redis.published[0][0] == "hermes:all"


@pytest.mark.asyncio
async def test_protocol_serialize_deserialize():
    from bus.protocol import Protocol
    msg = Message(
        event_type=EventType.CEO_PROGRESS,
        source="ceo",
        target="hermes",
        payload={"overall_pct": 75}
    )
    raw = Protocol.serialize(msg)
    restored = Protocol.deserialize(raw)
    assert restored.event_type == msg.event_type
    assert restored.source == msg.source
    assert restored.target == msg.target
    assert restored.payload == msg.payload
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_bus.py -v
```
预期: FAIL

- [ ] **Step 3: 实现 events.py**

```python
# bus/events.py
CHANNEL_ALL = "hermes:all"
CHANNEL_HERMES = "hermes:direct:hermes"
CHANNEL_CEO = "hermes:direct:ceo"


def agent_channel(target: str) -> str:
    return f"hermes:agent:{target}"


def channels_for(target: str) -> list[str]:
    channels = [CHANNEL_ALL]
    if target:
        channels.append(agent_channel(target))
    return channels
```

- [ ] **Step 4: 实现 protocol.py**

```python
# bus/protocol.py
import json
from models.message import Message, EventType


class Protocol:
    @staticmethod
    def serialize(msg: Message) -> str:
        return msg.model_dump_json()

    @staticmethod
    def deserialize(raw: str) -> Message:
        return Message.model_validate_json(raw)
```

- [ ] **Step 5: 实现 redis_bus.py**

```python
# bus/redis_bus.py
import redis.asyncio as redis
import os
from models.message import Message
from bus.events import CHANNEL_ALL, agent_channel


class RedisBus:
    def __init__(self, redis_url: str | None = None):
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0")
        self.redis: redis.Redis | None = None
        self.pubsub: redis.client.PubSub | None = None
        self.ready = False

    async def connect(self):
        self.redis = redis.from_url(self.redis_url, decode_responses=True)
        self.pubsub = self.redis.pubsub()
        self.ready = True

    async def publish(self, msg: Message):
        raw = msg.model_dump_json()
        channels = [CHANNEL_ALL]
        if msg.target:
            channels.append(agent_channel(msg.target))
        for ch in channels:
            await self.redis.publish(ch, raw)

    async def subscribe(self, source: str, handler):
        channel = agent_channel(source)
        await self.pubsub.subscribe(channel, CHANNEL_ALL)
        async for raw_message in self.pubsub.listen():
            if raw_message["type"] == "message":
                from bus.protocol import Protocol
                msg = Protocol.deserialize(raw_message["data"])
                await handler(msg)

    async def close(self):
        if self.redis:
            await self.redis.close()
        self.ready = False
```

- [ ] **Step 6: 运行测试验证通过**

```bash
cd hermes-engine && REDIS_URL=redis://localhost:6379/15 python -m pytest tests/test_bus.py -v
```
预期: 全部 PASS (FakeRedis 走单元测试路径)

- [ ] **Step 7: 提交**

```bash
git add hermes-engine/bus/ hermes-engine/tests/test_bus.py
git commit -m "feat: add Redis message bus with pub/sub"
```

---

### Task 4: Agent 基类 + 注册表

**Files:**
- Create: `hermes-engine/swarm/base.py`
- Create: `hermes-engine/swarm/registry.py`
- Create: `hermes-engine/tests/test_agent_base.py`

- [ ] **Step 1: 编写 Agent 基类和注册表测试**

```python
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
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_agent_base.py -v
```
预期: FAIL

- [ ] **Step 3: 实现 base.py**

```python
# swarm/base.py
from models.agent import AgentInfo, AgentRole, AgentStatus
from models.task import Task
from models.message import Message, EventType


class BaseAgent:
    def __init__(self, name: str, role: AgentRole, capabilities: list[str]):
        self.info = AgentInfo(name=name, role=role, capabilities=capabilities)
        self._bus = None

    @property
    def bus(self):
        return self._bus

    def set_bus(self, bus):
        self._bus = bus

    async def on_task_assign(self, task: Task):
        self.info.status = AgentStatus.BUSY
        self.info.current_task_id = task.id
        task.status = "in_progress"
        result = await self.execute(task)
        await self.deliver(task.id, result)

    async def execute(self, task: Task) -> dict:
        raise NotImplementedError

    async def report_progress(self, task_id: str, pct: float):
        if self._bus:
            msg = Message(
                event_type=EventType.TASK_PROGRESS,
                source=self.info.role.value,
                target="ceo",
                payload={"task_id": task_id, "pct": pct}
            )
            await self._bus.publish(msg)

    async def request_help(self, task_id: str, help_msg: str):
        if self._bus:
            msg = Message(
                event_type=EventType.TASK_BLOCKED,
                source=self.info.role.value,
                target="ceo",
                payload={"task_id": task_id, "message": help_msg}
            )
            await self._bus.publish(msg)
        self.info.status = AgentStatus.BLOCKED

    async def deliver(self, task_id: str, result: dict):
        self.info.status = AgentStatus.IDLE
        self.info.current_task_id = None
        if self._bus:
            msg = Message(
                event_type=EventType.TASK_COMPLETE,
                source=self.info.role.value,
                target="ceo",
                payload={"task_id": task_id, "result": result}
            )
            await self._bus.publish(msg)
```

- [ ] **Step 4: 实现 registry.py**

```python
# swarm/registry.py
from models.agent import AgentRole, AgentStatus
from swarm.base import BaseAgent


class AgentRegistry:
    def __init__(self):
        self._agents: dict[AgentRole, BaseAgent] = {}

    def register(self, agent: BaseAgent):
        self._agents[agent.info.role] = agent

    def get(self, role: AgentRole) -> BaseAgent | None:
        return self._agents.get(role)

    def list_all(self) -> list[BaseAgent]:
        return list(self._agents.values())

    def list_by_status(self, status: AgentStatus) -> list[BaseAgent]:
        return [a for a in self._agents.values() if a.info.status == status]

    def list_busy(self) -> list[BaseAgent]:
        return self.list_by_status(AgentStatus.BUSY)
```

- [ ] **Step 5: 运行测试验证通过**

```bash
cd hermes-engine && python -m pytest tests/test_agent_base.py -v
```
预期: 全部 PASS

- [ ] **Step 6: 提交**

```bash
git add hermes-engine/swarm/base.py hermes-engine/swarm/registry.py hermes-engine/tests/test_agent_base.py
git commit -m "feat: add BaseAgent and AgentRegistry"
```

---

### Task 5: CEO Agent（任务拆分 + 调度）

**Files:**
- Create: `hermes-engine/ceo/planner.py`
- Create: `hermes-engine/ceo/scheduler.py`
- Create: `hermes-engine/ceo/agent.py`
- Create: `hermes-engine/tests/test_ceo.py`

- [ ] **Step 1: 编写 CEO 测试**

```python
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
    assert "designer" in stage1_roles
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_ceo.py -v
```
预期: FAIL

- [ ] **Step 3: 实现 planner.py**

```python
# ceo/planner.py
from models.task import Task, TaskPriority


class CEPlanner:
    def breakdown(self, task: Task) -> list[Task]:
        plan = [
            {"title": f"[文案] {task.title}", "assigned_to": "script_writer", "desc": "撰写视频脚本、标题和描述文案"},
            {"title": f"[创意] {task.title}", "assigned_to": "creative", "desc": "视频创意构思与分镜设计"},
            {"title": f"[素材] {task.title}", "assigned_to": "designer", "desc": "准备或生成视觉素材、封面图"},
            {"title": f"[配音] {task.title}", "assigned_to": "voice", "desc": "AI配音生成、调整音色语速"},
            {"title": f"[剪辑] {task.title}", "assigned_to": "editor", "desc": "视频剪辑合成、转场特效、输出"},
            {"title": f"[发布] {task.title}", "assigned_to": "publisher", "desc": "多平台发布、账号匹配"},
        ]
        subtasks = []
        for item in plan:
            st = Task(
                title=item["title"],
                description=item["desc"],
                assigned_to=item["assigned_to"],
                parent_task_id=task.id,
                priority=task.priority,
            )
            subtasks.append(st)
        return subtasks
```

- [ ] **Step 4: 实现 scheduler.py**

```python
# ceo/scheduler.py
from models.task import Task


class CEOScheduler:
    PIPELINE_ORDER = [
        "script_writer", "creative", "designer",
        "voice", "editor", "publisher",
    ]

    def determine_order(self, subtasks: list[Task]) -> list[Task]:
        def order_key(t: Task) -> int:
            try:
                return self.PIPELINE_ORDER.index(t.assigned_to)
            except ValueError:
                return 99
        return sorted(subtasks, key=order_key)

    def group_parallel(self, subtasks: list[Task]) -> list[list[Task]]:
        ordered = self.determine_order(subtasks)
        groups = []
        current_group = []
        current_order = -1
        task_order_map = {}
        for t in ordered:
            try:
                task_order_map[t.id] = self.PIPELINE_ORDER.index(t.assigned_to)
            except ValueError:
                task_order_map[t.id] = 99

        for t in ordered:
            o = task_order_map[t.id]
            if current_order < 0 or o == current_order:
                current_group.append(t)
            else:
                if current_group:
                    groups.append(current_group)
                current_group = [t]
            current_order = o
        if current_group:
            groups.append(current_group)
        return groups
```

- [ ] **Step 5: 实现 agent.py**

```python
# ceo/agent.py
from models.agent import AgentRole
from models.task import Task, TaskStatus
from models.message import Message, EventType
from swarm.base import BaseAgent
from ceo.planner import CEPlanner
from ceo.scheduler import CEOScheduler


class CEOAgent(BaseAgent):
    def __init__(self):
        super().__init__("CEO", AgentRole.CEO, ["planning", "scheduling", "coordination"])
        self.planner = CEPlanner()
        self.scheduler = CEOScheduler()
        self.active_plans: dict[str, list[Task]] = {}

    async def execute(self, task: Task) -> dict:
        subtasks = self.planner.breakdown(task)
        self.active_plans[task.id] = subtasks

        if self._bus:
            plan_msg = Message(
                event_type=EventType.CEO_PLAN,
                source=self.info.role.value,
                target="hermes",
                payload={
                    "task_id": task.id,
                    "subtask_count": len(subtasks),
                    "subtask_ids": [st.id for st in subtasks],
                }
            )
            await self._bus.publish(plan_msg)

            for st in subtasks:
                assign_msg = Message(
                    event_type=EventType.TASK_ASSIGN,
                    source=self.info.role.value,
                    target=st.assigned_to,
                    payload={"task": st.model_dump()}
                )
                await self._bus.publish(assign_msg)

        return {
            "plan": [st.model_dump() for st in subtasks],
            "total_subtasks": len(subtasks),
        }

    async def handle_progress(self, msg: Message):
        await self.report_progress(
            msg.payload.get("task_id", ""),
            msg.payload.get("pct", 0)
        )

    async def handle_complete(self, msg: Message):
        task_id = msg.payload.get("task_id")
        await self.report_progress(task_id, 100.0)
```

- [ ] **Step 6: 运行测试验证通过**

```bash
cd hermes-engine && python -m pytest tests/test_ceo.py -v
```
预期: 全部 PASS

- [ ] **Step 7: 提交**

```bash
git add hermes-engine/ceo/ hermes-engine/tests/test_ceo.py
git commit -m "feat: add CEO agent with planner and scheduler"
```

---

### Task 6: Hermes 主控 Agent（监督 + 模式管理）

**Files:**
- Create: `hermes-engine/hermes/supervisor.py`
- Create: `hermes-engine/hermes/mode_manager.py`
- Create: `hermes-engine/hermes/agent.py`
- Create: `hermes-engine/tests/test_hermes.py`

- [ ] **Step 1: 编写 Hermes 测试**

```python
# tests/test_hermes.py
import pytest
from unittest.mock import AsyncMock, patch
from models.task import Task, TaskStatus
from models.agent import AgentRole
from models.message import Message, EventType
from hermes.supervisor import Supervisor
from hermes.mode_manager import ModeManager, SystemMode


def test_supervisor_check_no_deadline():
    sup = Supervisor()
    task = Task(title="无期限任务")
    assert sup.check(task) is None


def test_supervisor_check_80_percent_warning():
    from datetime import datetime, timedelta
    sup = Supervisor()
    task = Task(
        title="快到期",
        deadline=datetime.utcnow() + timedelta(hours=1),
        created_at=datetime.utcnow() - timedelta(hours=5),
    )
    task.deadline = datetime.utcnow() + timedelta(minutes=12)
    task.created_at = datetime.utcnow() - timedelta(hours=1)
    result = sup.check(task)
    assert result in ("warning", "reminder")


def test_supervisor_check_past_deadline():
    from datetime import datetime, timedelta
    sup = Supervisor()
    task = Task(
        title="已过期",
        deadline=datetime.utcnow() - timedelta(hours=1),
    )
    result = sup.check(task)
    assert result == "escalate"


def test_mode_manager_default():
    mm = ModeManager()
    assert mm.current_mode == SystemMode.AUTO


def test_mode_manager_toggle():
    mm = ModeManager()
    mm.switch(SystemMode.MANUAL)
    assert mm.current_mode == SystemMode.MANUAL
    mm.switch(SystemMode.AUTO)
    assert mm.current_mode == SystemMode.AUTO


def test_mode_manager_is_manual():
    mm = ModeManager()
    mm.switch(SystemMode.MANUAL)
    assert mm.is_manual is True
    mm.switch(SystemMode.AUTO)
    assert mm.is_manual is False
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_hermes.py -v
```
预期: FAIL

- [ ] **Step 3: 实现 supervisor.py**

```python
# hermes/supervisor.py
from datetime import datetime
from models.task import Task, TaskStatus


class Supervisor:
    def __init__(self, check_interval: int = 30):
        self.check_interval = check_interval

    def check(self, task: Task) -> str | None:
        if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.FAILED):
            return None
        if task.deadline is None:
            return None
        now = datetime.utcnow()
        elapsed = (now - task.created_at).total_seconds()
        total = (task.deadline - task.created_at).total_seconds()
        if total <= 0:
            return None
        ratio = elapsed / total
        if now > task.deadline:
            return "escalate"
        elif ratio >= 1.0:
            return "warning"
        elif ratio >= 0.8:
            return "reminder"
        return None

    async def urge(self, task: Task, bus) -> list[Message]:
        level = self.check(task)
        if level is None:
            return []
        messages = []
        if level == "reminder":
            messages.append(Message(
                event_type="hermes:urge",
                source="hermes",
                target="ceo",
                payload={"task_id": task.id, "level": "reminder", "message": f"任务 {task.title} 即将到期，请加快进度"}
            ))
        elif level == "warning":
            messages.append(Message(
                event_type="hermes:urge",
                source="hermes",
                target="ceo",
                payload={"task_id": task.id, "level": "warning", "message": f"任务 {task.title} 已超时！请立即处理"}
            ))
        elif level == "escalate":
            messages.append(Message(
                event_type="hermes:urge",
                source="hermes",
                target="ceo",
                payload={"task_id": task.id, "level": "escalate", "message": f"任务 {task.title} 严重超时，建议重分配或取消"}
            ))
        for msg in messages:
            await bus.publish(msg)
        return messages
```

- [ ] **Step 4: 实现 mode_manager.py**

```python
# hermes/mode_manager.py
from enum import Enum


class SystemMode(str, Enum):
    AUTO = "auto"
    MANUAL = "manual"


class ModeManager:
    def __init__(self):
        self.current_mode: SystemMode = SystemMode.AUTO

    @property
    def is_manual(self) -> bool:
        return self.current_mode == SystemMode.MANUAL

    def switch(self, mode: SystemMode):
        self.current_mode = mode

    def toggle(self):
        if self.current_mode == SystemMode.AUTO:
            self.current_mode = SystemMode.MANUAL
        else:
            self.current_mode = SystemMode.AUTO
```

- [ ] **Step 5: 实现 agent.py**

```python
# hermes/agent.py
from models.agent import AgentRole
from models.task import Task, TaskStatus, TaskPriority
from models.message import Message, EventType
from swarm.base import BaseAgent
from hermes.supervisor import Supervisor
from hermes.mode_manager import ModeManager, SystemMode


class HermesAgent(BaseAgent):
    def __init__(self):
        super().__init__("Hermes", AgentRole.HERMES, ["supervision", "mode_control", "user_interface"])
        self.supervisor = Supervisor(check_interval=30)
        self.mode_manager = ModeManager()
        self.active_tasks: dict[str, Task] = {}

    async def execute(self, task: Task) -> dict:
        if self.mode_manager.is_manual:
            return {"mode": "manual", "status": "pending_user_action", "task": task.model_dump()}

        self.active_tasks[task.id] = task

        if self._bus:
            msg = Message(
                event_type=EventType.HERMES_TASK_CREATE,
                source=self.info.role.value,
                target="ceo",
                payload={"task": task.model_dump()}
            )
            await self._bus.publish(msg)

        return {"mode": "auto", "task_id": task.id, "dispatched_to": "ceo"}

    async def handle_user_command(self, command: str, deadline_hours: float = 24) -> Task:
        task = Task(
            title=command,
            description=command,
            priority=TaskPriority.NORMAL,
        )
        from datetime import datetime, timedelta
        task.deadline = datetime.utcnow() + timedelta(hours=deadline_hours)
        await self.on_task_assign(task)
        return task

    def set_mode(self, mode: str):
        if mode == "manual":
            self.mode_manager.switch(SystemMode.MANUAL)
        else:
            self.mode_manager.switch(SystemMode.AUTO)

    async def run_supervision_cycle(self, bus):
        for task in list(self.active_tasks.values()):
            await self.supervisor.urge(task, bus)
```

- [ ] **Step 6: 运行测试验证通过**

```bash
cd hermes-engine && python -m pytest tests/test_hermes.py -v
```
预期: 全部 PASS

- [ ] **Step 7: 提交**

```bash
git add hermes-engine/hermes/ hermes-engine/tests/test_hermes.py
git commit -m "feat: add Hermes agent with supervisor and mode manager"
```

---

### Task 7: 10 个子 Agent 角色实现

**Files:**
- Create: `hermes-engine/swarm/roles/script_writer.py`
- Create: `hermes-engine/swarm/roles/creative.py`
- Create: `hermes-engine/swarm/roles/designer.py`
- Create: `hermes-engine/swarm/roles/voice.py`
- Create: `hermes-engine/swarm/roles/editor.py`
- Create: `hermes-engine/swarm/roles/publisher.py`
- Create: `hermes-engine/swarm/roles/data_analyst.py`
- Create: `hermes-engine/swarm/roles/project_manager.py`
- Create: `hermes-engine/swarm/roles/developer.py`
- Create: `hermes-engine/swarm/roles/generalist.py`
- Create: `hermes-engine/tests/test_roles.py`

- [ ] **Step 1: 编写角色测试**

```python
# tests/test_roles.py
import pytest
from models.task import Task
from models.agent import AgentRole
from swarm.roles.script_writer import ScriptWriterAgent
from swarm.roles.creative import CreativeAgent
from swarm.roles.designer import DesignerAgent
from swarm.roles.voice import VoiceAgent
from swarm.roles.editor import EditorAgent
from swarm.roles.publisher import PublisherAgent
from swarm.roles.data_analyst import DataAnalystAgent
from swarm.roles.project_manager import ProjectManagerAgent
from swarm.roles.developer import DeveloperAgent
from swarm.roles.generalist import GeneralistAgent


@pytest.mark.asyncio
async def test_script_writer_execute():
    agent = ScriptWriterAgent()
    task = Task(title="写Docker运维文案")
    result = await agent.execute(task)
    assert "script" in result
    assert "title" in result


@pytest.mark.asyncio
async def test_voice_agent_execute():
    agent = VoiceAgent()
    task = Task(title="配音任务")
    result = await agent.execute(task)
    assert "voice_url" in result or "tts_text" in result


@pytest.mark.asyncio
async def test_publisher_execute():
    agent = PublisherAgent()
    task = Task(title="发布视频")
    result = await agent.execute(task)
    assert "platforms" in result


@pytest.mark.asyncio
async def test_data_analyst_execute():
    agent = DataAnalystAgent()
    task = Task(title="分析昨日数据")
    result = await agent.execute(task)
    assert "analysis" in result


@pytest.mark.asyncio
async def test_all_roles_have_correct_role():
    agents = [
        (ScriptWriterAgent(), AgentRole.SCRIPT_WRITER),
        (CreativeAgent(), AgentRole.CREATIVE),
        (DesignerAgent(), AgentRole.DESIGNER),
        (VoiceAgent(), AgentRole.VOICE),
        (EditorAgent(), AgentRole.EDITOR),
        (PublisherAgent(), AgentRole.PUBLISHER),
        (DataAnalystAgent(), AgentRole.DATA_ANALYST),
        (ProjectManagerAgent(), AgentRole.PROJECT_MANAGER),
        (DeveloperAgent(), AgentRole.DEVELOPER),
        (GeneralistAgent(), AgentRole.GENERALIST),
    ]
    for agent, expected_role in agents:
        assert agent.info.role == expected_role
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_roles.py -v
```
预期: FAIL

- [ ] **Step 3: 实现所有 10 个子 Agent**

```python
# swarm/roles/script_writer.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class ScriptWriterAgent(BaseAgent):
    def __init__(self):
        super().__init__("文案Agent", AgentRole.SCRIPT_WRITER, ["writing", "editing", "seo"])

    async def execute(self, task: Task) -> dict:
        return {
            "script": f"[AI生成的文案脚本占位] 主题: {task.title}",
            "title": task.title,
            "description": task.description,
            "status": "draft",
            "message": "文案Agent: 脚本草稿已生成，后续子系统2(云模型API)接入后将调用NVIDIA NIM实际生成内容"
        }
```

```python
# swarm/roles/creative.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class CreativeAgent(BaseAgent):
    def __init__(self):
        super().__init__("创意Agent", AgentRole.CREATIVE, ["brainstorming", "storyboarding", "trend_analysis"])

    async def execute(self, task: Task) -> dict:
        return {
            "concept": f"视频创意方案",
            "storyboard": [f"分镜1: 引入 {task.title}", "分镜2: 核心内容", "分镜3: 总结"],
            "style": "科技感/数据可视化风格",
            "message": "创意Agent: 分镜构思完成，后续接入AI模型生成详细分镜图"
        }
```

```python
# swarm/roles/designer.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class DesignerAgent(BaseAgent):
    def __init__(self):
        super().__init__("设计Agent", AgentRole.DESIGNER, ["image_generation", "cover_design", "visual_assets"])

    async def execute(self, task: Task) -> dict:
        return {
            "assets": {"cover": "封面图URL占位", "thumbnails": []},
            "message": "设计Agent: 素材清单已准备，后续接入NVIDIA Sana/Flux生成实际素材"
        }
```

```python
# swarm/roles/voice.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class VoiceAgent(BaseAgent):
    def __init__(self):
        super().__init__("配音Agent", AgentRole.VOICE, ["tts", "voice_cloning", "audio_editing"])

    async def execute(self, task: Task) -> dict:
        return {
            "tts_text": f"待配音文本: {task.title}",
            "voice_profile": "男性-专业沉稳",
            "speed": 1.0,
            "message": "配音Agent: 配音参数已配置，后续接入NVIDIA TTS或火山引擎TTS生成实际音频"
        }
```

```python
# swarm/roles/editor.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class EditorAgent(BaseAgent):
    def __init__(self):
        super().__init__("剪辑Agent", AgentRole.EDITOR, ["video_compositing", "transitions", "subtitles", "color_grading"])

    async def execute(self, task: Task) -> dict:
        return {
            "timeline": [
                {"time": "0:00", "action": "片头", "asset": "intro"},
                {"time": "0:05", "action": "正文开始", "asset": "main"},
                {"time": "4:50", "action": "片尾", "asset": "outro"},
            ],
            "transitions": ["淡入淡出"],
            "subtitles": {"font": "默认", "size": 24, "position": "底部"},
            "message": "剪辑Agent: 时间线已编排，后续接入视频合成引擎生成成品"
        }
```

```python
# swarm/roles/publisher.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class PublisherAgent(BaseAgent):
    def __init__(self):
        super().__init__("发布Agent", AgentRole.PUBLISHER, ["multi_platform", "scheduling", "account_management"])

    async def execute(self, task: Task) -> dict:
        return {
            "platforms": [
                {"name": "B站", "status": "ready", "account": "默认账号"},
                {"name": "抖音", "status": "ready", "account": "默认账号"},
                {"name": "YouTube", "status": "ready", "account": "默认账号"},
                {"name": "微信公众号", "status": "ready", "account": "默认账号"},
                {"name": "今日头条", "status": "ready", "account": "默认账号"},
                {"name": "快手", "status": "ready", "account": "默认账号"},
                {"name": "西瓜视频", "status": "ready", "account": "默认账号"},
            ],
            "schedule": "立即发布",
            "message": "发布Agent: 发布清单已准备，后续子系统6实现实际平台API对接"
        }
```

```python
# swarm/roles/data_analyst.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class DataAnalystAgent(BaseAgent):
    def __init__(self):
        super().__init__("数据分析Agent", AgentRole.DATA_ANALYST, ["metrics", "nlp", "recommendations", "reporting"])

    async def execute(self, task: Task) -> dict:
        return {
            "analysis": {
                "metrics": {"播放量": "待回收", "点赞": "待回收", "评论": "待回收"},
                "sentiment": "待分析",
                "recommendation": "数据尚未回收，建议发布时间18:00-20:00",
            },
            "message": "数据分析Agent: 分析框架已就绪，后续接入各平台API拉取实际数据"
        }
```

```python
# swarm/roles/project_manager.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class ProjectManagerAgent(BaseAgent):
    def __init__(self):
        super().__init__("项目管理Agent", AgentRole.PROJECT_MANAGER, ["scheduling", "risk_management", "resource_planning"])

    async def execute(self, task: Task) -> dict:
        return {
            "timeline": {"预估耗时": "30分钟", "里程碑": ["文案完成", "素材准备", "视频合成", "发布上线"]},
            "risks": ["素材生成质量可能不达标", "平台限流风险"],
            "message": "项目管理Agent: 项目计划已排定"
        }
```

```python
# swarm/roles/developer.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class DeveloperAgent(BaseAgent):
    def __init__(self):
        super().__init__("开发Agent", AgentRole.DEVELOPER, ["api_integration", "tooling", "automation", "debugging"])

    async def execute(self, task: Task) -> dict:
        return {
            "technical_notes": {
                "推荐模型": "NVIDIA NIM (Llama/Nemotron)",
                "降级方案": "DeepSeek / 通义千问",
                "API状态": "待子系统2实现",
            },
            "message": "开发Agent: 技术方案已评估"
        }
```

```python
# swarm/roles/generalist.py
from swarm.base import BaseAgent
from models.agent import AgentRole
from models.task import Task


class GeneralistAgent(BaseAgent):
    def __init__(self):
        super().__init__("主事Agent", AgentRole.GENERALIST, ["anything", "backup", "coordination"])

    async def execute(self, task: Task) -> dict:
        return {
            "action": f"万金油处理: {task.title}",
            "note": "承接未被其他Agent覆盖的任务",
            "message": "主事Agent: 已兜底处理"
        }
```

- [ ] **Step 4: 运行测试验证通过**

```bash
cd hermes-engine && python -m pytest tests/test_roles.py -v
```
预期: 全部 PASS

- [ ] **Step 5: 提交**

```bash
git add hermes-engine/swarm/roles/ hermes-engine/tests/test_roles.py
git commit -m "feat: implement all 10 sub-agent roles"
```

---

### Task 8: FastAPI 服务 + WebSocket

**Files:**
- Create: `hermes-engine/api/server.py`
- Create: `hermes-engine/api/routes/hermes_routes.py`
- Create: `hermes-engine/api/routes/task_routes.py`
- Create: `hermes-engine/api/routes/ws_routes.py`
- Create: `hermes-engine/api/app_factory.py`
- Create: `hermes-engine/tests/test_api.py`

- [ ] **Step 1: 编写 API 测试**

```python
# tests/test_api.py
import pytest
from httpx import AsyncClient, ASGITransport
from api.server import create_app
from hermes.agent import HermesAgent
from ceo.agent import CEOAgent
from swarm.registry import AgentRegistry
from swarm.roles.generalist import GeneralistAgent


@pytest.fixture
def app():
    hermes = HermesAgent()
    ceo = CEOAgent()
    registry = AgentRegistry()
    registry.register(GeneralistAgent())
    return create_app(hermes, ceo, registry)


@pytest.mark.asyncio
async def test_health_check(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_send_command_auto_mode(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/hermes/command", json={
            "command": "生成一个Docker运维教学视频",
            "deadline_hours": 2
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "auto"
        assert "task_id" in data


@pytest.mark.asyncio
async def test_send_command_manual_mode(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/hermes/mode", json={"mode": "manual"})
        assert resp.status_code == 200

        resp = await client.post("/api/hermes/command", json={
            "command": "生成一个视频"
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["mode"] == "manual"
        assert data["status"] == "pending_user_action"


@pytest.mark.asyncio
async def test_list_agents(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/agents")
        assert resp.status_code == 200
        agents = resp.json()["agents"]
        assert len(agents) >= 1


@pytest.mark.asyncio
async def test_get_tasks_empty(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/api/tasks")
        assert resp.status_code == 200
        assert resp.json()["tasks"] == []


@pytest.mark.asyncio
async def test_websocket_endpoint_exists(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/ws")
        assert resp.status_code in (200, 426)
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd hermes-engine && python -m pytest tests/test_api.py -v
```
预期: FAIL

- [ ] **Step 3: 实现 app_factory.py**

```python
# api/app_factory.py
import asyncio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from bus.redis_bus import RedisBus


def create_app(hermes_agent, ceo_agent, agent_registry):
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
    app.state.tasks: list = []

    @app.on_event("startup")
    async def startup():
        await app.state.bus.connect()

    @app.on_event("shutdown")
    async def shutdown():
        await app.state.bus.close()

    from api.routes.hermes_routes import router as hermes_router
    from api.routes.task_routes import router as task_router
    from api.routes.ws_routes import router as ws_router

    app.include_router(hermes_router)
    app.include_router(task_router)
    app.include_router(ws_router)

    @app.get("/health")
    async def health():
        return {"status": "ok", "version": "0.1.0"}

    return app
```

- [ ] **Step 4: 实现 hermes_routes.py**

```python
# api/routes/hermes_routes.py
from fastapi import APIRouter, Request
from pydantic import BaseModel

router = APIRouter(prefix="/api/hermes", tags=["hermes"])


class CommandRequest(BaseModel):
    command: str
    deadline_hours: float = 24.0


class ModeRequest(BaseModel):
    mode: str


@router.post("/command")
async def send_command(req: CommandRequest, request: Request):
    hermes = request.app.state.hermes
    bus = request.app.state.bus
    hermes.set_bus(bus)
    task = await hermes.handle_user_command(req.command, req.deadline_hours)
    request.app.state.tasks.append(task)
    return await hermes.execute(task)


@router.post("/mode")
async def set_mode(req: ModeRequest, request: Request):
    hermes = request.app.state.hermes
    hermes.set_mode(req.mode)
    return {"mode": hermes.mode_manager.current_mode.value}


@router.get("/mode")
async def get_mode(request: Request):
    hermes = request.app.state.hermes
    return {"mode": hermes.mode_manager.current_mode.value}


@router.get("/agents")
async def list_agents(request: Request):
    registry = request.app.state.registry
    hermes = request.app.state.hermes
    ceo = request.app.state.ceo
    agents = [
        {"id": hermes.info.id, "name": hermes.info.name, "role": hermes.info.role.value, "status": hermes.info.status.value},
        {"id": ceo.info.id, "name": ceo.info.name, "role": ceo.info.role.value, "status": ceo.info.status.value},
    ]
    for agent in registry.list_all():
        agents.append({
            "id": agent.info.id, "name": agent.info.name,
            "role": agent.info.role.value, "status": agent.info.status.value
        })
    return {"agents": agents}
```

- [ ] **Step 5: 实现 task_routes.py**

```python
# api/routes/task_routes.py
from fastapi import APIRouter, Request

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("")
async def list_tasks(request: Request):
    tasks = request.app.state.tasks
    return {"tasks": [t.model_dump() for t in tasks]}


@router.get("/{task_id}")
async def get_task(task_id: str, request: Request):
    for task in request.app.state.tasks:
        if task.id == task_id:
            return {"task": task.model_dump()}
    return {"error": "not found"}, 404
```

- [ ] **Step 6: 实现 ws_routes.py**

```python
# api/routes/ws_routes.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter(prefix="/ws", tags=["websocket"])


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active_connections.append(ws)

    def disconnect(self, ws: WebSocket):
        self.active_connections.remove(ws)

    async def broadcast(self, message: dict):
        import json
        for conn in self.active_connections:
            try:
                await conn.send_text(json.dumps(message, default=str))
            except Exception:
                pass


manager = ConnectionManager()


@router.websocket("")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            await ws.send_text(f'{{"echo": "{data}"}}')
    except WebSocketDisconnect:
        manager.disconnect(ws)
```

- [ ] **Step 7: 实现 server.py**

```python
# api/server.py
from hermes.agent import HermesAgent
from ceo.agent import CEOAgent
from swarm.registry import AgentRegistry
from swarm.roles.script_writer import ScriptWriterAgent
from swarm.roles.creative import CreativeAgent
from swarm.roles.designer import DesignerAgent
from swarm.roles.voice import VoiceAgent
from swarm.roles.editor import EditorAgent
from swarm.roles.publisher import PublisherAgent
from swarm.roles.data_analyst import DataAnalystAgent
from swarm.roles.project_manager import ProjectManagerAgent
from swarm.roles.developer import DeveloperAgent
from swarm.roles.generalist import GeneralistAgent
from api.app_factory import create_app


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
    return create_app(hermes, ceo, registry)


app = create_full_app()
```

- [ ] **Step 8: 运行测试验证通过**

```bash
cd hermes-engine && python -m pytest tests/test_api.py -v
```
预期: 全部 PASS

- [ ] **Step 9: 提交**

```bash
git add hermes-engine/api/ hermes-engine/tests/test_api.py
git commit -m "feat: add FastAPI server with REST endpoints and WebSocket"
```

---

### Task 9: 集成测试 — 全链路验证

**Files:**
- Create: `hermes-engine/tests/test_integration.py`

- [ ] **Step 1: 编写集成测试**

```python
# tests/test_integration.py
import pytest
from models.task import Task
from models.message import Message, EventType
from models.agent import AgentRole
from hermes.agent import HermesAgent
from ceo.agent import CEOAgent
from swarm.registry import AgentRegistry
from swarm.roles.script_writer import ScriptWriterAgent
from swarm.roles.voice import VoiceAgent
from swarm.roles.editor import EditorAgent
from swarm.roles.publisher import PublisherAgent


class FakeBus:
    def __init__(self):
        self.messages: list[Message] = []

    async def publish(self, msg: Message):
        self.messages.append(msg)

    async def close(self):
        pass


@pytest.mark.asyncio
async def test_full_pipeline_hermes_to_ceo_to_subagent():
    bus = FakeBus()

    hermes = HermesAgent()
    hermes.set_bus(bus)

    ceo = CEOAgent()
    ceo.set_bus(bus)

    registry = AgentRegistry()
    script_agent = ScriptWriterAgent()
    script_agent.set_bus(bus)
    voice_agent = VoiceAgent()
    voice_agent.set_bus(bus)
    editor_agent = EditorAgent()
    editor_agent.set_bus(bus)
    publisher_agent = PublisherAgent()
    publisher_agent.set_bus(bus)
    registry.register(script_agent)
    registry.register(voice_agent)
    registry.register(editor_agent)
    registry.register(publisher_agent)

    # Step 1: Hermes receives command
    task = await hermes.handle_user_command("制作Docker运维视频", deadline_hours=24)
    result = await hermes.execute(task)
    assert result["mode"] == "auto"
    assert result["task_id"] == task.id

    # Step 2: Hermes published task_create to CEO
    task_create_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_TASK_CREATE]
    assert len(task_create_msgs) == 1
    assert task_create_msgs[0].target == "ceo"

    # Step 3: CEO breaks down and assigns
    await ceo.on_task_assign(task)
    plan_msgs = [m for m in bus.messages if m.event_type == EventType.CEO_PLAN]
    assert len(plan_msgs) == 1
    assert plan_msgs[0].payload["subtask_count"] >= 4

    assign_msgs = [m for m in bus.messages if m.event_type == EventType.TASK_ASSIGN]
    assigned_roles = {m.target for m in assign_msgs}
    assert "script_writer" in assigned_roles
    assert "voice" in assigned_roles
    assert "editor" in assigned_roles
    assert "publisher" in assigned_roles


@pytest.mark.asyncio
async def test_supervisor_detects_overdue():
    from datetime import datetime, timedelta
    from hermes.supervisor import Supervisor
    from hermes.agent import HermesAgent

    bus = FakeBus()
    hermes = HermesAgent()
    hermes.set_bus(bus)

    sup = Supervisor()
    task = Task(
        title="紧急任务",
        deadline=datetime.utcnow() - timedelta(hours=1),
        created_at=datetime.utcnow() - timedelta(hours=3),
    )
    await sup.urge(task, bus)
    urge_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_URGE]
    assert len(urge_msgs) >= 1
    assert urge_msgs[0].payload["level"] == "escalate"


@pytest.mark.asyncio
async def test_mode_switch_blocks_ceo_dispatch():
    bus = FakeBus()
    hermes = HermesAgent()
    hermes.set_bus(bus)
    hermes.set_mode("manual")

    task = await hermes.handle_user_command("做个视频")
    result = await hermes.execute(task)
    assert result["mode"] == "manual"
    assert result["status"] == "pending_user_action"

    # No CEO dispatch in manual mode
    task_create_msgs = [m for m in bus.messages if m.event_type == EventType.HERMES_TASK_CREATE]
    assert len(task_create_msgs) == 0
```

- [ ] **Step 2: 运行集成测试**

```bash
cd hermes-engine && python -m pytest tests/test_integration.py -v
```
预期: 全部 PASS

- [ ] **Step 3: 提交**

```bash
git add hermes-engine/tests/test_integration.py
git commit -m "test: add full pipeline integration tests"
```

---

### Task 10: 最终验证和文档

- [ ] **Step 1: 运行全部测试**

```bash
cd hermes-engine && python -m pytest tests/ -v --tb=short
```
预期: 全部 PASS，无失败

- [ ] **Step 2: 安装依赖并启动开发环境**

```bash
cd hermes-engine
pip install -r requirements.txt
docker compose up -d redis postgres
python -m uvicorn api.server:app --reload --port 8000
```

- [ ] **Step 3: 手动测试 API**

```bash
curl -X POST http://localhost:8000/api/hermes/command \
  -H "Content-Type: application/json" \
  -d '{"command": "生成Docker运维教学视频，目标B站和抖音", "deadline_hours": 2}'
```
预期: 返回 JSON 包含 mode: "auto", task_id

- [ ] **Step 4: 提交**

```bash
git add . && git commit -m "chore: finalize swarm engine implementation"
```