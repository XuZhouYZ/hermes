# 子系统5B：Swarm 可视化前端 — Agent 房间视图 + 管线 DAG + 操作

**日期:** 2026-05-04
**状态:** 设计完成
**范围:** 子系统 5B/5 — Agent 详情面板(Drawer)、Agent 伪3D卡通房间视图、管线 DAG 流程图(React Flow)、管线编辑/操作

---

## 1. 概述

在 5A 基础上扩展三个核心功能：

1. **Agent 房间视图** — 将 AgentStatus 的卡片网格替换为俯视斜角伪3D卡通办公室，Agent 为卡通小人，状态联动动画
2. **Agent 详情 Drawer** — 点击 Agent 小人弹出侧边详情面板
3. **管线 DAG 可视化 + 操作** — 用 React Flow 替换 Timeline，展示任务 DAG 流程图，支持重试/取消/优先级操作

**依赖：** 5A 已实现的 SWR hooks、WebSocket、Layout、主题配置全部复用。

---

## 2. 新增依赖

| 包 | 版本 | 用途 |
|---|------|------|
| @xyflow/react | ^12+ | React Flow v12 — DAG 流程图 |
| @dagrejs/dagre | ^1+ | DAG 自动布局算法（LR 方向排列节点） |

**不引入：** Three.js、Babylon.js 等重量级 3D 库。伪3D 全部用 CSS transform + SVG 实现。

---

## 3. 新增文件结构

```
hermes-web/src/
├── pages/
│   ├── AgentStatus.tsx        # 修改：卡片网格 → 房间视图
│   └── PipelineMonitor.tsx    # 修改：Timeline → React Flow DAG
├── components/
│   ├── AgentRoom.tsx          # 新增：伪3D卡通房间容器
│   ├── AgentDesk.tsx          # 新增：单个工位（桌+电脑+呼吸灯+小人）
│   ├── AgentCharacter.tsx     # 新增：卡通小人与状态动画
│   ├── RoomDecoration.tsx     # 新增：静态房间装饰（沙发/绿植/白板）
│   ├── AgentDetailDrawer.tsx  # 新增：Agent 详情侧边抽屉
│   ├── PipelineDAG.tsx        # 新增：React Flow DAG 流程图
│   ├── TaskNode.tsx           # 新增：DAG 任务节点（自定义 React Flow 节点）
│   └── TaskEdge.tsx           # 新增：DAG 边（自定义边样式）
└── api/
    └── client.ts              # 修改：新增 useTask + postTaskAction hooks
```

---

## 4. Agent 房间视图详细设计

### 4.1 AgentRoom 容器

一个俯视斜角（约30°倾斜）的伪3D办公室房间视图：

- **房间背景**：静态浅色墙面（#1e1e2e 渐变）+ 木色地板（CSS 渐变 + perspective 变换）
- **房间尺寸**：CSS viewport 单位，响应式缩放
- **房间俯视角**：`transform: perspective(1200px) rotateX(25deg)` 应用于地板层，墙面层不做变换

房间布局区域划分：
- **工位区占 70%**：中央网格排列的工位
- **休闲区占 30%**：角落/边缘的装饰区

### 4.2 AgentDesk 工位组件

每个 Agent 对应一个工位，从左到右、从上到下排列：

```
┌─────────────────────┐
│  Agent 名称 (上方)   │
│  ┌───────────────┐  │
│  │  🖥️ 电脑屏幕  │  │  ← 伪3D办公桌（CSS 梯形 + 阴影）
│  └───────────────┘  │
│  ┌─呼吸灯─┐        │  ← 状态呼吸灯：busy=黄脉冲 / idle=绿 / blocked=红 / offline=灰
│  │  ●     │        │
│  └────────┘        │
│  🧑 卡通小人       │  ← AgentCharacter
└─────────────────────┘
```

组件 props：
```typescript
interface AgentDeskProps {
  agent: AgentItem;
  row: number;
  col: number;
  onClick: (agent: AgentItem) => void;
}
```

### 4.3 AgentCharacter 卡通小人

统一风格的简约卡通小人，用纯 SVG 实现（约 20-30 path 元素）：

**角色形象映射：**
| 角色 | 头部装饰 | 身体颜色 |
|------|----------|---------|
| script_writer | 📝 笔 | #89b4fa |
| creative | 💡 灯泡 | #cba6f7 |
| designer | 🎨 画笔 | #f38ba8 |
| voice | 🎤 麦克风 | #a6e3a1 |
| editor | ✂️ 剪刀 | #f9e2af |
| publisher | 📡 信号 | #94e2d5 |
| data_analyst | 📊 图表 | #fab387 |
| project_manager | 📋 板 | #b4befe |
| developer | 💻 屏幕 | #74c7ec |
| generalist | ⭐ 星 | #cdd6f4 |
| ceo | 👔 领带 | #f5c2e7 |
| hermes | 🏛️ 花冠 | #89dceb |

**状态动画（极简、低消耗）：**

| 状态 | 小人位置 | 动画 | 呼吸灯 |
|------|---------|------|--------|
| busy | 固定坐在工位电脑前 | 无移动，仅打字微动 | 黄色脉冲 `@keyframes pulse` 1.5s |
| idle | 在休闲区/工位周边缓慢移动 | CSS `translate` 随机偏移，`transition: 3s ease`，每隔 8-12 秒随机选择新位置 | 绿色常亮 |
| blocked | 静止在工位旁 | 无动画 | 红色常亮 |
| offline | 静止在工位旁，灰色 | 无动画 | 灰色暗淡 |

**idle 移动实现：**
- 使用 `useEffect` + `setInterval(8000~12000)` 随机更新 CSS `transform: translate(x, y)`
- 位置范围限制在房间边界内（通过 props 传入边界）
- 移动用 `transition: transform 3s ease-in-out` 平滑过渡
- 小人停下时在沙发/绿植旁显示休息姿态（SVG 切换一个 "坐/倚靠" 变体）

### 4.4 RoomDecoration 静态装饰

用内联 SVG 实现的低多边形装饰元素，全部静态不动画：

**装饰清单：**
- **沙发 + 小茶几**：房间左侧休闲区，SVG 约 50 行 path
- **绿植 x3**：房间角落和工位间隙，SVG 约 20 行 path 每个
- **公告白板**：墙上挂的矩形，显示 "Team Status" 文字（CSS text）
- **地垫**：休闲区底部的浅色矩形区域

所有装饰用 `position: absolute` 定位在房间容器内，`pointer-events: none` 不影响交互。

### 4.5 AgentDetailDrawer 详情抽屉

点击任意 Agent 小人/工位时弹出 Ant Design Drawer：

```
┌─────────────────────────┐
│  ← Agent 详情           │
├─────────────────────────┤
│  名称: VideoEditor-01   │
│  角色: editor   [Tag]   │
│  状态: busy    [Tag]    │
│  当前任务: task-abc123  │
│  ─────────────────────  │
│  能力列表:              │
│  • 视频剪辑             │
│  • 音频合成             │
│  • 字幕添加             │
│  ─────────────────────  │
│  最后心跳: 2 分钟前     │
└─────────────────────────┘
```

Drawer 配置：
- `width={400}`
- `placement="right"`
- 暗色背景（#1e1e2e），Catppuccin 主题色文字

---

## 5. 管线 DAG 可视化详细设计

### 5.1 PipelineDAG 组件

用 React Flow 替换 5A 的 Timeline，展示任务间 parent/child 关系：

**布局方向：** LR（Left-Right，从左到右），用户在浏览器中确认选择

**数据来源：**
- `GET /api/dashboard/pipelines/{task_id}` — 获取管线事件列表
- `GET /api/tasks` — 获取所有任务，构建 parent/child 关系图
- `GET /api/tasks/{task_id}` — 获取单个任务详情

**DAG 构建逻辑：**
1. 从事件列表中提取所有 `task:assign` 事件，得到任务集合
2. 从 `Task.parent_task_id` 字段构建边
3. 任务按状态着色节点

### 5.2 TaskNode 自定义节点

替代 React Flow 默认节点，每个节点展示一个任务卡片：

```
┌──────────────────────────┐
│ [Tag:状态]  🎬 任务标题  │
│ ───────────────────────  │
│ 角色: editor             │
│ 进度: ████████░░ 75%     │
│ ───────────────────────  │
│ [重试] [取消] [↑优先级]  │  ← 操作按钮（仅非终态任务显示）
└──────────────────────────┘
```

节点状态颜色（边缘/accent）：
| 状态 | 颜色 | Catppuccin |
|------|------|-----------|
| completed | 绿 | #a6e3a1 |
| in_progress | 黄 | #f9e2af |
| pending | 蓝 | #89b4fa |
| failed | 红 | #f38ba8 |
| blocked | 橙 | #fab387 |

### 5.3 TaskEdge 自定义边

- 默认：灰色实线 `#6c7086`
- 当前活跃路径（子任务 in_progress）：蓝色实线 `#89b4fa`，带流动动画 `strokeDashoffset`
- 失败路径：红色虚线 `#f38ba8`
- 完成：绿色实线 `#a6e3a1`

### 5.4 管线操作

在 DAG 节点上的操作按钮，调用新增的后端 API：

**操作类型：**
| 操作 | 按钮 | 条件 | API |
|------|------|------|-----|
| 重试 | 🔄 重试 | status=failed | `POST /api/tasks/{id}/retry` |
| 取消 | ✖ 取消 | status=in_progress/pending | `POST /api/tasks/{id}/cancel` |
| 提升优先级 | ⬆ 提优先级 | status=pending/in_progress | `POST /api/tasks/{id}/priority` body: `{priority: "high/urgent"}` |

操作反馈：Ant Design `message.success` / `message.error`

**注意：** 这三个 POST 端点需要后端补充实现。前端先写好调用代码，后端作为 5B 的一部分同步添加。若后端未实现（API 返回 404/500），前端用 `try/catch` + Ant Design `message.error` 提示 "操作失败：后端端点未实现"，按钮不预先禁用。

### 5.5 DAG 交互

- **缩放/平移**：React Flow 内置支持
- **节点点击**：高亮选中节点，侧边显示任务详情（复用 Drawer 模式）
- **面板布局**：左侧 DAG 流程图，右侧 (可选) 详情抽屉
- **minimap**：React Flow 内置小地图，右下角显示全局视图
- **自动布局**：使用 `@dagrejs/dagre` 算法自动排列节点，LR 方向

---

## 6. API 变更

### 6.1 前端新增 hooks（client.ts）

```typescript
// 获取单个任务详情
export function useTask(taskId: string | null) {
  return useSWR<{ task: TaskDetail }>(
    taskId ? `/tasks/${taskId}` : null,
    fetcher,
  );
}

// 任务操作
export async function postTaskAction(taskId: string, action: 'retry' | 'cancel',): Promise<unknown> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/${action}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) throw new Error(`Task action failed: ${res.status}`);
  return res.json();
}

export async function postTaskPriority(taskId: string, priority: string): Promise<unknown> {
  const res = await fetch(`${API_BASE}/tasks/${taskId}/priority`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ priority }),
  });
  if (!res.ok) throw new Error(`Priority change failed: ${res.status}`);
  return res.json();
}
```

### 6.2 新增 TypeScript 接口

```typescript
export interface TaskDetail {
  id: string;
  title: string;
  description: string;
  status: string;
  priority: string;
  progress: number;
  assigned_to: string | null;
  parent_task_id: string | null;
  deadline: string | null;
  result: string | null;
  error_message: string | null;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
}

export interface AgentDetail {
  name: string;
  role: string;
  status: string;
  current_task_id: string | null;
  capabilities: string;
  last_heartbeat: string | null;
}
```

### 6.3 后端需补充的端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/tasks/{id}/retry` | POST | 重试失败任务 |
| `/api/tasks/{id}/cancel` | POST | 取消任务 |
| `/api/tasks/{id}/priority` | POST | 调整优先级 |

---

## 7. 路由变更

无新增路由。改造现有两个路由对应的页面组件：

- `/agents` → `AgentStatus.tsx`（内部从卡片网格改为房间视图）
- `/pipeline` → `PipelineMonitor.tsx`（内部从 Timeline 改为 DAG）

---

## 8. 性能保障

| 策略 | 说明 |
|------|------|
| 无 3D 引擎 | CSS transform + SVG，不引入 Three.js/Babylon.js |
| 静态装饰 | 房间装饰零动画，pointer-events: none |
| 动画极简 | 仅呼吸灯(1.5s pulse) + idle 位移(3s transition) |
| React Flow 按需渲染 | 节点虚拟化，仅渲染可视区域 |
| SVG 内联 | 小人/装饰内联 SVG，不加载外部图片 |
| 响应式布局 | 工位按行列自适应，房间尺寸用 viewport 单位 |

---

## 9. 成功标准

- [ ] Agent 页面展示伪3D卡通房间视图，替代卡片网格
- [ ] 11 种角色的小人形象正确显示角色特征
- [ ] 4 种状态动画正确：busy=坐+黄灯, idle=移动+绿灯, blocked=静+红灯, offline=静+灰灯
- [ ] 点击小人弹出 Agent 详情 Drawer
- [ ] 房间装饰（沙发/绿植/白板）静态显示
- [ ] 管线页面展示 DAG 流程图（LR 布局），替代 Timeline
- [ ] 节点显示任务状态/进度/角色，边按状态着色
- [ ] 失败任务可点重试，进行中/待处理任务可取消/提优先级
- [ ] React Flow 支持缩放/平移/小地图
- [ ] 低配设备（无独显）流畅运行 60fps
- [ ] 窗口缩放时工位布局自动响应

---

## 10. 与 5A 的关系

- 5A 所有 `api/client.ts` hooks 复用（`useAgents`, `usePipelineEvents`, `useTasks`）
- 5A `api/ws.ts` WebSocket 连接复用
- 5A 组件复用：`Layout`, `LiveIndicator`, `StatCard`, 主题
- 5A 路由不变，只替换路由对应的页面组件内部实现
