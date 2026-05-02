# Hermes 蜂群引擎核心 — 设计规格书

**日期:** 2026-05-02
**状态:** 设计中
**范围:** 子系统 1/6 — 蜂群引擎核心

---

## 1. 概述

Hermes 蜂群引擎是一个三层多Agent协作框架：

```
用户 → Hermes(主控/老板) → CEO(执行总裁) → 10个子Agent(部门员工)
```

### 三层职责

| 层级 | 比喻 | 职责 |
|------|------|------|
| Hermes | 公司老板 | 接收用户指令、设定目标期限、督促CEO、模式切换（自动/手动）、向用户汇报 |
| CEO | 执行总裁 | 拆解任务、制定执行计划、调度子Agent、跟踪进度、协调依赖关系 |
| 子Agent | 部门员工 | 执行各自专业工作，通过消息总线接收任务和汇报进度 |

### 10个子Agent角色

| # | 角色 | 职责 |
|---|------|------|
| 1 | 文案 Agent | 视频脚本、标题、描述撰写 |
| 2 | 创意 Agent | 视频创意构思、分镜设计、热点追踪 |
| 3 | 设计 Agent | 视觉设计、封面图、素材制作 |
| 4 | 配音 Agent | TTS语音合成、音色选择、语速调整 |
| 5 | 剪辑 Agent | 视频合成、转场特效、调色输出 |
| 6 | 发布 Agent | 多平台分发、账号管理、定时发布 |
| 7 | 数据分析 Agent | 数据回收、分析复盘、AI改进建议 |
| 8 | 项目管理 Agent | 进度管理、资源协调、风险预警 |
| 9 | 开发 Agent | 技术落地、API对接、工具开发 |
| 10 | 主事 Agent | 万金油角色，缺啥补啥，兜底支持 |

---

## 2. 技术架构

### 技术栈

| 组件 | 选型 | 原因 |
|------|------|------|
| 语言 | Python 3.12+ | AI生态完善 |
| Web框架 | FastAPI | 原生WebSocket + async |
| 消息中间件 | Redis | Pub/Sub + 缓存 + 任务队列 |
| 任务队列 | Celery + Redis | 异步Worker = Agent载体 |
| 实时通信 | WebSocket | 前端实时推送Agent状态 |
| 数据库 | PostgreSQL | 任务、消息、交付物持久化 |
| 前端 | React + Vite | 蜂群可视化 + 管理面板 |

### 消息协议

采用事件驱动消息总线，事件类型：

| 事件 | 方向 | 说明 |
|------|------|------|
| `hermes:command` | 用户 → Hermes | 用户输入指令 |
| `hermes:task_create` | Hermes → CEO | 下达新任务+期限 |
| `hermes:urge` | Hermes → CEO | 督促超时任务 |
| `ceo:plan` | CEO → Hermes | 上报执行计划 |
| `ceo:progress` | CEO → Hermes | 上报整体进度 |
| `task:assign` | CEO → 子Agent | 分配子任务 |
| `task:progress` | 子Agent → CEO | 汇报子任务进度 |
| `task:complete` | 子Agent → CEO | 交付成果 |
| `task:blocked` | 子Agent → CEO | 遇阻塞求助 |
| `task:timeout` | Hermes → CEO/子Agent | 超时警告 |
| `bus:broadcast` | 任意 → 前端 | 推送到WebSocket |

### Agent基类接口

```python
class BaseAgent:
    agent_id: str
    role: str
    capabilities: list[str]

    async def on_task_assign(task: Task) -> None       # 接收任务
    async def execute(task: Task) -> ActionResult      # 执行业务逻辑
    async def report_progress(task_id: str, pct: float)# 汇报进度
    async def request_help(task_id: str, msg: str)     # 请求协助
    async def deliver(task_id: str, result: Any)       # 交付成果
```

### 督促机制

- Hermes 对每个任务设定期限（用户指定或默认值）
- 任务超期 80% 时间 → Hermes 发提醒
- 任务超期 100% 时间 → Hermes 发警告，抄送用户
- 任务超期 150% 时间 → Hermes 升级处理（重分配或询问用户）
- 每 30 秒轮询检查所有活跃任务状态

### 自动/手动模式

- 自动模式：Hermes → CEO → 蜂群自动工作
- 手动模式：蜂群休眠，用户通过管理面板逐步操作
- 切换为即时生效，正在进行的自动任务不受影响（运行到结束）

---

## 3. 目录结构

```
hermes-engine/
├── hermes/
│   ├── __init__.py
│   ├── agent.py              # Hermes Agent 主逻辑
│   ├── supervisor.py         # 督促引擎
│   └── mode_manager.py       # 自动/手动模式管理
├── ceo/
│   ├── __init__.py
│   ├── agent.py              # CEO Agent
│   ├── planner.py            # 任务拆分
│   └── scheduler.py          # 调度分发
├── swarm/
│   ├── __init__.py
│   ├── base.py               # Agent 基类
│   ├── registry.py           # Agent 注册表
│   └── roles/
│       ├── __init__.py
│       ├── script_writer.py
│       ├── creative.py
│       ├── designer.py
│       ├── voice.py
│       ├── editor.py
│       ├── publisher.py
│       ├── data_analyst.py
│       ├── project_manager.py
│       ├── developer.py
│       └── generalist.py
├── bus/
│   ├── __init__.py
│   ├── redis_bus.py          # Redis Pub/Sub
│   ├── protocol.py           # 消息数据结构
│   └── events.py             # 事件枚举
├── api/
│   ├── __init__.py
│   ├── server.py             # FastAPI 入口
│   └── routes/
│       ├── __init__.py
│       ├── hermes_routes.py  # Hermes 对话 API
│       ├── task_routes.py    # 任务管理 API
│       └── ws_routes.py      # WebSocket 推送
├── models/
│   ├── __init__.py
│   ├── task.py               # 任务数据模型
│   ├── agent.py              # Agent 数据模型
│   └── message.py            # 消息数据模型
├── db/
│   ├── __init__.py
│   ├── connection.py         # PostgreSQL 连接
│   └── migrations/
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

---

## 4. 依赖关系

```
第1阶段依赖:
  - Redis (消息总线 + 任务队列)
  - PostgreSQL (持久化)
  - Python 3.12+

被依赖（后续子系统）:
  - 子系统2 (云模型API层)  ← 蜂群引擎提供 Agent SDK
  - 子系统4 (后端面板)      ← 蜂群引擎提供 API
  - 子系统5 (前端可视化)    ← 蜂群引擎提供 WebSocket
```

---

## 5. 成功标准

- [ ] 用户可在终端向 Hermes 发送指令
- [ ] Hermes 将任务转发 CEO，CEO 拆解并分配给子Agent
- [ ] 子Agent 通过消息总线接收任务、汇报进度、交付成果
- [ ] 前端 WebSocket 实时接收蜂群状态
- [ ] Hermes 督促引擎按时检查并催促超时任务
- [ ] 自动/手动模式可在运行时切换