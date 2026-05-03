# 子系统4：后端 API + 数据看板 — 设计规格书

**日期:** 2026-05-03
**状态:** 设计完成
**范围:** 子系统 4/6 — 后端API持久化 + SQLite数据库层 + 6视图只读数据看板

---

## 1. 概述

为 Hermes 引擎增加 SQLite 持久化层，替换现有内存数据结构。新增 6 个只读 Dashboard API 端点，支撑任务概览、Agent 状态、管线监控、API 用量、告警中心、成本分析 6 个数据视图。通过 WebSocket 实时推送看板更新。

**架构选择：** 单体扩展方案 — 在现有 FastAPI 进程中直接集成 SQLAlchemy async + aiosqlite，不引入额外进程或服务。

**不包含：** 素材管理 UI、视频编辑器面板、发布管理面板（属于后续子系统）。

---

## 2. 数据库模型

使用 SQLAlchemy 2.0 async ORM，连接 aiosqlite。4 张核心表：

### 2.1 task_records

替换现有 `app.state.tasks` 内存列表。

| 列名 | 类型 | 说明 |
|------|------|------|
| id | TEXT (PK) | UUID |
| title | TEXT | 任务标题 |
| status | TEXT | pending / in_progress / completed / blocked / failed |
| priority | TEXT | low / normal / high / urgent |
| assigned_to | TEXT | 分配的角色 |
| parent_task_id | TEXT | 父任务 ID |
| payload | TEXT (JSON) | 任务附加数据 |
| progress | REAL | 0-100 进度 |
| result | TEXT (nullable) | 执行结果摘要 |
| error_message | TEXT (nullable) | 失败原因 |
| created_at | DATETIME | 创建时间 |
| started_at | DATETIME (nullable) | 开始时间 |
| completed_at | DATETIME (nullable) | 完成时间 |
| deadline | DATETIME (nullable) | 截止时间 |

索引：`(status, created_at)`

### 2.2 agent_snapshots

定时快照表，每 30 秒由后台协程写入一行所有 Agent 的当前状态。

| 列名 | 类型 | 说明 |
|------|------|------|
| id | TEXT (PK) | UUID |
| agent_id | TEXT | Agent 唯一标识 |
| agent_name | TEXT | Agent 名称 |
| role | TEXT | 角色枚举值 |
| status | TEXT | idle / busy / blocked / offline |
| current_task_id | TEXT (nullable) | 当前执行的任务 ID |
| capabilities | TEXT (JSON) | 能力列表 |
| snapshot_at | DATETIME | 快照时间 |

索引：`(role, snapshot_at)`

### 2.3 pipeline_events

所有 pipeline 相关事件原样存入，形成完整事件时间线。

| 列名 | 类型 | 说明 |
|------|------|------|
| id | TEXT (PK) | UUID |
| parent_task_id | TEXT | 所属父任务 |
| event_type | TEXT | 事件类型 (pipeline:start, task:assign, subtask:heartbeat, ...) |
| source | TEXT | 发送方 |
| target | TEXT | 接收方 |
| payload | TEXT (JSON) | 事件载荷 |
| timestamp | DATETIME | 事件时间 |

索引：`(parent_task_id, event_type)`

### 2.4 api_usage_logs

ModelRouter 每次 provider 调用记录一行。

| 列名 | 类型 | 说明 |
|------|------|------|
| id | TEXT (PK) | UUID |
| provider | TEXT | 提供者名称 (nvidia_nim, deepseek, ...) |
| model_type | TEXT | text / image / speech |
| model_name | TEXT | 模型名称 |
| tokens_used | INTEGER | Token 消耗 |
| success | BOOLEAN | 调用是否成功 |
| called_at | DATETIME | 调用时间 |
| error_msg | TEXT (nullable) | 失败原因 |
| duration_ms | INTEGER | 调用耗时毫秒 |

索引：`(provider, called_at)`

---

## 3. API 端点

### 3.1 新增 Dashboard 端点

全部只读，GET 方法。

| 端点 | 视图 | 返回数据 |
|------|------|----------|
| `GET /api/dashboard/tasks/summary` | 任务概览 | 总数、按状态分布、最近 7 天趋势 |
| `GET /api/dashboard/agents` | Agent 状态 | 所有 Agent 最新快照 |
| `GET /api/dashboard/pipelines/{task_id}` | 管线监控 | 指定任务的事件时间线 |
| `GET /api/dashboard/api-usage` | API 用量 | 各 provider 调用次数、成功率、token 总量 |
| `GET /api/dashboard/alerts` | 告警中心 | 失败任务 + 升级事件 + 重试耗尽 |
| `GET /api/dashboard/cost` | 成本分析 | 按 provider 汇总调用、token、估算成本（定价常量硬编码在代码中，不调外部API） |

### 3.2 改造现有端点

`task_routes.py` 从内存列表改为 DB 查询：

- `GET /api/tasks` — `SELECT * FROM task_records ORDER BY created_at DESC LIMIT 50`
- `GET /api/tasks/{id}` — `SELECT * FROM task_records WHERE id = ?`
- 新增查询参数：`?status=in_progress`、`?assigned_to=editor`

---

## 4. 数据写入机制

### 4.1 DBWriter 单例

```python
class DBWriter:
    async def save_task(self, task: Task) -> None: ...              # upsert
    async def update_task_status(self, task_id, status, progress) -> None: ...
    async def save_pipeline_event(self, msg: Message) -> None: ...
    async def save_api_usage(self, provider, model_type, model_name,
                             tokens, success, duration_ms, error="") -> None: ...
    async def save_agent_snapshot(self, agents: list[AgentInfo]) -> None: ...
```

### 4.2 写入钩子位置

| 触发点 | 写入动作 |
|--------|----------|
| `HermesAgent.execute()` | `save_task(task)` + `update_task_status(...)` |
| `CEOAgent.execute()` | `save_task(task)` (子任务) |
| `PipelineRunner._publish()` | `save_pipeline_event(msg)` |
| `ModelRouter.generate_*()` | `save_api_usage(...)` (调用后) |
| 定时协程 (每 30s) | `save_agent_snapshot(all_agents)` |

---

## 5. WebSocket 实时推送

新增 `/ws/dashboard` 频道，与现有 `/ws` echo 频道并存。

推送消息类型：

| type | 触发 | 数据 |
|------|------|------|
| `task_update` | 任务状态变化 | task_id, status, progress |
| `pipeline_event` | 管线事件 | parent_task_id, event_type, source, progress |
| `agent_status` | Agent 状态变化 | agents: [{name, status, current_task}] |
| `alert` | 失败/升级事件 | alert_type, message |

实现：DBWriter 写入后，同时 broadcast 到 dashboard WS ConnectionManager。

---

## 6. 目录结构

```
hermes-engine/
├── db/
│   ├── __init__.py          # 已存在
│   ├── database.py          # SQLAlchemy async engine + session factory
│   ├── models.py            # 4 张 ORM 模型
│   └── crud.py              # DBWriter 单例 + 查询函数
├── api/routes/
│   ├── dashboard_routes.py  # 新增：6 个 Dashboard 端点
│   ├── task_routes.py       # 改造：从内存 → DB 查询
│   └── ws_routes.py         # 改造：新增 /ws/dashboard 频道
└── tests/
    ├── test_db_models.py    # ORM 模型 CRUD 测试
    ├── test_dashboard_api.py # Dashboard 端点测试
    └── test_db_writer.py    # DBWriter 钩子测试
```

---

## 7. 成功标准

- [ ] SQLite 数据库文件自动创建 (hermes.db)
- [ ] task_records 替代内存 app.state.tasks，task_routes 从 DB 读取
- [ ] 6 个 Dashboard API 端点全部可用并返回正确数据
- [ ] Pipeline 事件自动写入 pipeline_events 表
- [ ] ModelRouter 调用自动写入 api_usage_logs 表
- [ ] Agent 快照每 30 秒自动写入 agent_snapshots 表
- [ ] /ws/dashboard WebSocket 频道实时推送 4 种消息类型
- [ ] 全部现有 124 个测试继续通过

---

## 8. 依赖

新增 Python 包：
- `sqlalchemy[asyncio]>=2.0.0`
- `aiosqlite>=0.20.0`

无新外部服务（SQLite 是文件数据库）。
