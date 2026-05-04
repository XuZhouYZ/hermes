# Subsystem 5B: Agent Room View + Pipeline DAG Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the AgentStatus card grid with a pseudo-3D cartoon office room view and the PipelineMonitor timeline with an interactive React Flow DAG, plus add an Agent detail drawer and task operations (retry/cancel/priority).

**Architecture:** CSS transform (`perspective` + `rotateX`) creates the pseudo-3D room effect; inline SVG renders agent characters and decorations with no 3D engine. React Flow v12 with dagre layout renders the pipeline DAG with custom TaskNode/TaskEdge. New backend endpoints enable task operations. All 5A hooks, WebSocket, Layout, and theme are reused unchanged.

**Tech Stack:** React 18 + TypeScript 5 + Vite 5 + Ant Design 5 + SWR 2 + @xyflow/react ^12 + @dagrejs/dagre ^1 + CSS transforms + inline SVG

---

## File Structure

### New files (frontend)
| File | Responsibility |
|------|---------------|
| `hermes-web/src/components/AgentRoom.tsx` | Pseudo-3D room container with perspective transform, floor, walls, desk grid layout |
| `hermes-web/src/components/AgentDesk.tsx` | Single workstation: desk shape, computer screen, breathing light |
| `hermes-web/src/components/AgentCharacter.tsx` | SVG cartoon character with role-specific appearance and status animations |
| `hermes-web/src/components/RoomDecoration.tsx` | Static SVG decorations: sofa, plants, whiteboard |
| `hermes-web/src/components/AgentDetailDrawer.tsx` | Ant Design Drawer showing agent details |
| `hermes-web/src/components/PipelineDAG.tsx` | React Flow DAG with dagre layout, minimap, controls |
| `hermes-web/src/components/TaskNode.tsx` | Custom React Flow node: task card with status, progress bar, action buttons |
| `hermes-web/src/components/TaskEdge.tsx` | Custom React Flow edge: colored by status, animated for active path |

### Modified files (frontend)
| File | Change |
|------|--------|
| `hermes-web/src/api/client.ts` | Add `useTask`, `postTaskAction`, `postTaskPriority` hooks; add `TaskDetail`, `AgentDetail` interfaces |
| `hermes-web/src/pages/AgentStatus.tsx` | Replace card grid with `<AgentRoom>` + `<AgentDetailDrawer>` |
| `hermes-web/src/pages/PipelineMonitor.tsx` | Replace Timeline + query input with `<PipelineDAG>` |
| `hermes-web/package.json` | Add `@xyflow/react` and `@dagrejs/dagre` dependencies |

### New files (backend)
| File | Responsibility |
|------|---------------|
| `hermes-engine/api/routes/task_action_routes.py` | POST endpoints: retry, cancel, priority |

### Modified files (backend)
| File | Change |
|------|--------|
| `hermes-engine/api/server.py` | Mount task action router |

### Test files
| File | Tests |
|------|-------|
| `hermes-engine/tests/test_task_action_routes.py` | Backend API tests for retry/cancel/priority |

---

### Task 1: Install React Flow + Dagre dependencies

**Files:**
- Modify: `hermes-web/package.json`

- [ ] **Step 1: Install packages**
Run:
```bash
cd hermes-web && npm install @xyflow/react @dagrejs/dagre
```
Expected: package.json updated with `@xyflow/react` and `@dagrejs/dagre`

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: no errors (new packages have type declarations)

- [ ] **Step 3: Commit**
```bash
git add hermes-web/package.json hermes-web/package-lock.json
git commit -m "chore(web): add @xyflow/react and @dagrejs/dagre dependencies"
```

---

### Task 2: Extend API client with task detail and action hooks

**Files:**
- Modify: `hermes-web/src/api/client.ts`

- [ ] **Step 1: Add TaskDetail and AgentDetail interfaces**
Append to `hermes-web/src/api/client.ts` after the existing `TaskItem` interface (line 128):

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

- [ ] **Step 2: Add useTask, postTaskAction, postTaskPriority hooks**
Append to `hermes-web/src/api/client.ts` after the `useTasks` function (line 136):

```typescript
export function useTask(taskId: string | null) {
  return useSWR<{ task: TaskDetail }>(
    taskId ? `/tasks/${taskId}` : null,
    fetcher,
  );
}

export async function postTaskAction(taskId: string, action: 'retry' | 'cancel'): Promise<unknown> {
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

- [ ] **Step 3: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS, no errors

- [ ] **Step 4: Commit**
```bash
git add hermes-web/src/api/client.ts
git commit -m "feat(web): add useTask, postTaskAction, postTaskPriority hooks and types"
```

---

### Task 3: Create AgentCharacter SVG component

**Files:**
- Create: `hermes-web/src/components/AgentCharacter.tsx`

- [ ] **Step 1: Write the AgentCharacter component**
Create `hermes-web/src/components/AgentCharacter.tsx`:

```typescript
import { useEffect, useState, useMemo } from 'react';

export interface AgentCharacterProps {
  role: string;
  status: 'idle' | 'busy' | 'blocked' | 'offline';
  size?: number;
}

const roleConfig: Record<string, { headIcon: string; bodyColor: string }> = {
  script_writer: { headIcon: 'pen', bodyColor: '#89b4fa' },
  creative: { headIcon: 'bulb', bodyColor: '#cba6f7' },
  designer: { headIcon: 'brush', bodyColor: '#f38ba8' },
  voice: { headIcon: 'mic', bodyColor: '#a6e3a1' },
  editor: { headIcon: 'scissors', bodyColor: '#f9e2af' },
  publisher: { headIcon: 'signal', bodyColor: '#94e2d5' },
  data_analyst: { headIcon: 'chart', bodyColor: '#fab387' },
  project_manager: { headIcon: 'board', bodyColor: '#b4befe' },
  developer: { headIcon: 'screen', bodyColor: '#74c7ec' },
  generalist: { headIcon: 'star', bodyColor: '#cdd6f4' },
  ceo: { headIcon: 'tie', bodyColor: '#f5c2e7' },
  hermes: { headIcon: 'crown', bodyColor: '#89dceb' },
};

const defaultRole = { headIcon: 'star', bodyColor: '#cdd6f4' };

function HeadIcon({ icon }: { icon: string }) {
  switch (icon) {
    case 'pen':
      return <path d="M16 6 L18 14 L16 12 L14 14 Z" fill="#89b4fa" stroke="#1e1e2e" strokeWidth="0.5" />;
    case 'bulb':
      return <circle cx="16" cy="7" r="3" fill="#f9e2af" stroke="#f9e2af" strokeWidth="0.5" />;
    case 'brush':
      return <path d="M14 5 Q16 3 18 5 L17 9 L15 9 Z" fill="#f38ba8" />;
    case 'mic':
      return <rect x="15" y="4" width="2" height="5" rx="1" fill="#a6e3a1" />;
    case 'scissors':
      return <><circle cx="14" cy="5" r="1.5" fill="none" stroke="#f9e2af" strokeWidth="0.8" /><circle cx="18" cy="5" r="1.5" fill="none" stroke="#f9e2af" strokeWidth="0.8" /><line x1="14" y1="6.5" x2="18" y2="10" stroke="#f9e2af" strokeWidth="0.8" /><line x1="18" y1="6.5" x2="14" y2="10" stroke="#f9e2af" strokeWidth="0.8" /></>;
    case 'signal':
      return <><circle cx="16" cy="6" r="1" fill="#94e2d5" /><path d="M13 4 A5 5 0 0 1 19 4" fill="none" stroke="#94e2d5" strokeWidth="0.6" /><path d="M11 2 A8 8 0 0 1 21 2" fill="none" stroke="#94e2d5" strokeWidth="0.6" /></>;
    case 'chart':
      return <><rect x="12" y="8" width="2" height="4" fill="#fab387" /><rect x="15" y="5" width="2" height="7" fill="#fab387" /><rect x="18" y="6" width="2" height="6" fill="#fab387" /></>;
    case 'board':
      return <rect x="13" y="4" width="6" height="5" rx="0.5" fill="#b4befe" stroke="#1e1e2e" strokeWidth="0.4" />;
    case 'screen':
      return <><rect x="13" y="4" width="6" height="4" rx="0.5" fill="#74c7ec" stroke="#1e1e2e" strokeWidth="0.4" /><line x1="16" y1="8" x2="16" y2="10" stroke="#74c7ec" strokeWidth="0.6" /></>;
    case 'star':
      return <polygon points="16,3 17.2,6 20,6.5 18,8.5 18.5,11.5 16,10 13.5,11.5 14,8.5 12,6.5 14.8,6" fill="#cdd6f4" />;
    case 'tie':
      return <path d="M15 10 L16 17 L17 10 Z" fill="#f5c2e7" />;
    case 'crown':
      return <path d="M12 6 L14 9 L16 5 L18 9 L20 6 L20 10 L12 10 Z" fill="#89dceb" />;
    default:
      return null;
  }
}

export default function AgentCharacter({ role, status, size = 32 }: AgentCharacterProps) {
  const cfg = roleConfig[role] ?? defaultRole;
  const [idleOffset, setIdleOffset] = useState({ x: 0, y: 0 });
  const [resting, setResting] = useState(false);

  useEffect(() => {
    if (status !== 'idle') {
      setIdleOffset({ x: 0, y: 0 });
      setResting(false);
      return;
    }
    const interval = 8000 + Math.random() * 4000;
    const timer = setInterval(() => {
      setIdleOffset({
        x: (Math.random() - 0.5) * 20,
        y: (Math.random() - 0.5) * 10,
      });
      setResting(Math.random() > 0.5);
    }, interval);
    return () => clearInterval(timer);
  }, [status]);

  const opacity = status === 'offline' ? 0.4 : 1;
  const translateX = status === 'idle' ? idleOffset.x : 0;
  const translateY = status === 'idle' ? idleOffset.y : 0;

  const bodyPath = useMemo(() => {
    if (status === 'busy') {
      // Seated version — shorter body
      return `M12 22 Q12 16 16 16 Q20 16 20 22 L20 28 L12 28 Z`;
    }
    if (resting && status === 'idle') {
      // Resting/leaning version
      return `M13 22 Q13 16 16 16 Q19 16 19 22 L19 28 L13 28 Z`;
    }
    // Standing version
    return `M13 18 Q13 12 16 12 Q19 12 19 18 L19 28 L13 28 Z`;
  }, [status, resting]);

  return (
    <svg
      width={size}
      height={size}
      viewBox="8 2 16 28"
      style={{
        opacity,
        transform: `translate(${translateX}px, ${translateY}px)`,
        transition: 'transform 3s ease-in-out',
        display: 'block',
      }}
    >
      {/* Head */}
      <circle cx="16" cy="10" r="4" fill={cfg.bodyColor} />
      {/* Head icon */}
      <HeadIcon icon={cfg.headIcon} />
      {/* Eyes */}
      <circle cx="14.5" cy="9.5" r="0.6" fill="#1e1e2e" />
      <circle cx="17.5" cy="9.5" r="0.6" fill="#1e1e2e" />
      {/* Body */}
      <path d={bodyPath} fill={cfg.bodyColor} />
      {/* Legs */}
      <rect x="13" y="28" width="2" height="3" rx="0.5" fill={cfg.bodyColor} opacity="0.8" />
      <rect x="17" y="28" width="2" height="3" rx="0.5" fill={cfg.bodyColor} opacity="0.8" />
      {/* Typing animation for busy */}
      {status === 'busy' && (
        <>
          <line x1="10" y1="24" x2="12" y2="22" stroke={cfg.bodyColor} strokeWidth="0.8" />
          <line x1="22" y1="24" x2="20" y2="22" stroke={cfg.bodyColor} strokeWidth="0.8" />
        </>
      )}
    </svg>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/AgentCharacter.tsx
git commit -m "feat(web): add AgentCharacter SVG component with role icons and status animations"
```

---

### Task 4: Create AgentDesk workstation component

**Files:**
- Create: `hermes-web/src/components/AgentDesk.tsx`

- [ ] **Step 1: Write the AgentDesk component**
Create `hermes-web/src/components/AgentDesk.tsx`:

```typescript
import { CSSProperties } from 'react';
import AgentCharacter from './AgentCharacter';
import type { AgentItem } from '../api/client';

export interface AgentDeskProps {
  agent: AgentItem;
  row: number;
  col: number;
  onClick: (agent: AgentItem) => void;
}

const statusLightColor: Record<string, string> = {
  busy: '#f9e2af',
  idle: '#a6e3a1',
  blocked: '#f38ba8',
  offline: '#6c7086',
};

export default function AgentDesk({ agent, row, col, onClick }: AgentDeskProps) {
  const lightColor = statusLightColor[agent.status] ?? '#6c7086';
  const isPulse = agent.status === 'busy';

  const deskStyle: CSSProperties = {
    position: 'absolute',
    left: `${col * 140 + 20}px`,
    top: `${row * 120 + 20}px`,
    width: 120,
    cursor: 'pointer',
    transition: 'transform 0.2s',
  };

  return (
    <div
      style={deskStyle}
      onClick={() => onClick(agent)}
      onMouseEnter={(e) => { e.currentTarget.style.transform = 'scale(1.05)'; }}
      onMouseLeave={(e) => { e.currentTarget.style.transform = 'scale(1)'; }}
    >
      {/* Agent name */}
      <div style={{
        fontSize: 10,
        color: '#cdd6f4',
        textAlign: 'center',
        marginBottom: 2,
        whiteSpace: 'nowrap',
        overflow: 'hidden',
        textOverflow: 'ellipsis',
      }}>
        {agent.name}
      </div>

      {/* Desk surface (trapezoid via CSS clip-path) */}
      <div style={{
        width: 100,
        height: 36,
        margin: '0 auto',
        background: '#313244',
        clipPath: 'polygon(5% 0%, 95% 0%, 100% 100%, 0% 100%)',
        borderRadius: 2,
        position: 'relative',
        boxShadow: '0 4px 8px rgba(0,0,0,0.3)',
      }}>
        {/* Computer screen */}
        <div style={{
          position: 'absolute',
          top: 3,
          left: '50%',
          transform: 'translateX(-50%)',
          width: 36,
          height: 24,
          background: '#11111b',
          borderRadius: 2,
          border: `1px solid ${lightColor}`,
        }}>
          {/* Screen content glow */}
          <div style={{
            position: 'absolute',
            inset: 2,
            background: `${lightColor}22`,
            borderRadius: 1,
          }} />
        </div>
      </div>

      {/* Desk legs */}
      <div style={{ margin: '0 auto', width: 90, display: 'flex', justifyContent: 'space-between' }}>
        <div style={{ width: 3, height: 8, background: '#45475a' }} />
        <div style={{ width: 3, height: 8, background: '#45475a' }} />
      </div>

      {/* Breathing light */}
      <div style={{
        margin: '4px auto 0',
        width: 8,
        height: 8,
        borderRadius: '50%',
        background: lightColor,
        boxShadow: `0 0 6px ${lightColor}`,
        animation: isPulse ? 'pulse 1.5s ease-in-out infinite' : 'none',
      }} />

      {/* Character */}
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        marginTop: 2,
      }}>
        <AgentCharacter role={agent.role} status={agent.status as 'idle' | 'busy' | 'blocked' | 'offline'} size={28} />
      </div>

      {/* Pulse keyframes — injected once via global style */}
      <style>{`
        @keyframes pulse {
          0%, 100% { opacity: 1; box-shadow: 0 0 6px ${lightColor}; }
          50% { opacity: 0.4; box-shadow: 0 0 2px ${lightColor}; }
        }
      `}</style>
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/AgentDesk.tsx
git commit -m "feat(web): add AgentDesk workstation component with desk, screen, breathing light"
```

---

### Task 5: Create RoomDecoration static SVG component

**Files:**
- Create: `hermes-web/src/components/RoomDecoration.tsx`

- [ ] **Step 1: Write the RoomDecoration component**
Create `hermes-web/src/components/RoomDecoration.tsx`:

```typescript
export default function RoomDecoration() {
  return (
    <div style={{ position: 'absolute', inset: 0, pointerEvents: 'none' }}>
      {/* Sofa + coffee table — left side lounge area */}
      <svg
        style={{ position: 'absolute', left: 8, bottom: 20, width: 100, height: 60 }}
        viewBox="0 0 100 60"
      >
        {/* Sofa back */}
        <path d="M5 15 Q5 5 15 5 L60 5 Q70 5 70 15 L70 35 L5 35 Z" fill="#45475a" />
        {/* Sofa seat */}
        <rect x="8" y="30" width="60" height="12" rx="3" fill="#585b70" />
        {/* Sofa arm left */}
        <rect x="2" y="15" width="8" height="28" rx="3" fill="#45475a" />
        {/* Sofa arm right */}
        <rect x="66" y="15" width="8" height="28" rx="3" fill="#45475a" />
        {/* Coffee table */}
        <rect x="78" y="32" width="18" height="10" rx="2" fill="#a6adc8" opacity="0.5" />
        {/* Table legs */}
        <rect x="80" y="42" width="2" height="6" fill="#a6adc8" opacity="0.4" />
        <rect x="94" y="42" width="2" height="6" fill="#a6adc8" opacity="0.4" />
      </svg>

      {/* Plant 1 — bottom-right corner */}
      <svg
        style={{ position: 'absolute', right: 12, bottom: 16, width: 28, height: 36 }}
        viewBox="0 0 28 36"
      >
        {/* Pot */}
        <path d="M6 26 L8 36 L20 36 L22 26 Z" fill="#fab387" opacity="0.7" />
        <rect x="5" y="24" width="18" height="3" rx="1" fill="#fab387" opacity="0.6" />
        {/* Leaves */}
        <ellipse cx="14" cy="16" rx="6" ry="10" fill="#a6e3a1" opacity="0.8" />
        <ellipse cx="10" cy="18" rx="4" ry="8" fill="#a6e3a1" opacity="0.6" transform="rotate(-20 10 18)" />
        <ellipse cx="18" cy="18" rx="4" ry="8" fill="#a6e3a1" opacity="0.6" transform="rotate(20 18 18)" />
      </svg>

      {/* Plant 2 — top-right corner */}
      <svg
        style={{ position: 'absolute', right: 8, top: 8, width: 22, height: 30 }}
        viewBox="0 0 22 30"
      >
        <path d="M5 22 L6 30 L16 30 L17 22 Z" fill="#fab387" opacity="0.7" />
        <rect x="4" y="20" width="14" height="2.5" rx="1" fill="#fab387" opacity="0.6" />
        <ellipse cx="11" cy="12" rx="5" ry="9" fill="#a6e3a1" opacity="0.7" />
        <ellipse cx="8" cy="14" rx="3" ry="7" fill="#a6e3a1" opacity="0.5" transform="rotate(-15 8 14)" />
      </svg>

      {/* Plant 3 — between desks area (middle-left) */}
      <svg
        style={{ position: 'absolute', left: 6, top: '40%', width: 18, height: 24 }}
        viewBox="0 0 18 24"
      >
        <path d="M4 18 L5 24 L13 24 L14 18 Z" fill="#fab387" opacity="0.7" />
        <rect x="3" y="16" width="12" height="2" rx="0.5" fill="#fab387" opacity="0.6" />
        <ellipse cx="9" cy="10" rx="4" ry="7" fill="#a6e3a1" opacity="0.7" />
      </svg>

      {/* Whiteboard — on the wall, top-center */}
      <div style={{
        position: 'absolute',
        top: 6,
        left: '50%',
        transform: 'translateX(-50%)',
        width: 140,
        height: 40,
        background: '#313244',
        borderRadius: 2,
        border: '1px solid #45475a',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}>
        <span style={{ color: '#6c7086', fontSize: 10 }}>Team Status</span>
      </div>

      {/* Floor mat — lounge area */}
      <div style={{
        position: 'absolute',
        left: 4,
        bottom: 10,
        width: 110,
        height: 70,
        background: '#313244',
        opacity: 0.3,
        borderRadius: 4,
      }} />
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/RoomDecoration.tsx
git commit -m "feat(web): add RoomDecoration static SVG decorations (sofa, plants, whiteboard)"
```

---

### Task 6: Create AgentDetailDrawer component

**Files:**
- Create: `hermes-web/src/components/AgentDetailDrawer.tsx`

- [ ] **Step 1: Write the AgentDetailDrawer component**
Create `hermes-web/src/components/AgentDetailDrawer.tsx`:

```typescript
import { Drawer, Tag, Typography, Descriptions } from 'antd';
import type { AgentItem } from '../api/client';

export interface AgentDetailDrawerProps {
  agent: AgentItem | null;
  onClose: () => void;
}

const statusColorMap: Record<string, string> = {
  idle: '#a6e3a1',
  busy: '#f9e2af',
  blocked: '#f38ba8',
  offline: '#6c7086',
};

const statusLabelMap: Record<string, string> = {
  idle: '空闲',
  busy: '忙碌',
  blocked: '阻塞',
  offline: '离线',
};

export default function AgentDetailDrawer({ agent, onClose }: AgentDetailDrawerProps) {
  const capabilities = agent?.capabilities
    ? agent.capabilities.split(',').map((s) => s.trim()).filter(Boolean)
    : [];

  return (
    <Drawer
      title="Agent 详情"
      placement="right"
      width={400}
      open={agent !== null}
      onClose={onClose}
      styles={{
        header: { background: '#1e1e2e', borderBottom: '1px solid #313244' },
        body: { background: '#1e1e2e', padding: '16px 24px' },
      }}
    >
      {agent && (
        <div>
          <Typography.Text strong style={{ color: '#cdd6f4', fontSize: 18 }}>
            {agent.name}
          </Typography.Text>

          <div style={{ marginTop: 12 }}>
            <Tag color={agent.role === 'ceo' ? '#89b4fa' : '#cba6f7'}>
              {agent.role}
            </Tag>
            <Tag color={statusColorMap[agent.status] ?? '#6c7086'}>
              {statusLabelMap[agent.status] ?? agent.status}
            </Tag>
          </div>

          <Descriptions
            column={1}
            size="small"
            style={{ marginTop: 16 }}
            labelStyle={{ color: '#6c7086' }}
            contentStyle={{ color: '#cdd6f4' }}
          >
            {agent.current_task_id && (
              <Descriptions.Item label="当前任务">
                {agent.current_task_id}
              </Descriptions.Item>
            )}
          </Descriptions>

          {capabilities.length > 0 && (
            <div style={{ marginTop: 16 }}>
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                能力列表
              </Typography.Text>
              <ul style={{ margin: '8px 0 0', paddingLeft: 20, color: '#cdd6f4', fontSize: 13 }}>
                {capabilities.map((cap) => (
                  <li key={cap}>{cap}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </Drawer>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/AgentDetailDrawer.tsx
git commit -m "feat(web): add AgentDetailDrawer side panel with agent info"
```

---

### Task 7: Create AgentRoom pseudo-3D container

**Files:**
- Create: `hermes-web/src/components/AgentRoom.tsx`

- [ ] **Step 1: Write the AgentRoom component**
Create `hermes-web/src/components/AgentRoom.tsx`:

```typescript
import { useState } from 'react';
import AgentDesk from './AgentDesk';
import RoomDecoration from './RoomDecoration';
import AgentDetailDrawer from './AgentDetailDrawer';
import type { AgentItem } from '../api/client';

export interface AgentRoomProps {
  agents: AgentItem[];
}

export default function AgentRoom({ agents }: AgentRoomProps) {
  const [selected, setSelected] = useState<AgentItem | null>(null);

  // Layout: max 5 desks per row
  const COLS = 5;

  return (
    <div style={{ position: 'relative' }}>
      {/* Wall layer (no transform) */}
      <div style={{
        position: 'absolute',
        inset: 0,
        height: 50,
        background: 'linear-gradient(180deg, #1e1e2e 0%, #181825 100%)',
        borderRadius: '8px 8px 0 0',
      }} />

      {/* Floor layer (perspective transform) */}
      <div style={{
        position: 'relative',
        minHeight: 400,
        background: 'linear-gradient(180deg, #181825 0%, #1e1e2e 100%)',
        borderRadius: 8,
        overflow: 'hidden',
        border: '1px solid #313244',
      }}>
        {/* Floor plane with perspective */}
        <div style={{
          position: 'absolute',
          inset: 0,
          background: `
            repeating-linear-gradient(
              90deg,
              transparent,
              transparent 139px,
              #313244 139px,
              #313244 140px
            ),
            repeating-linear-gradient(
              0deg,
              transparent,
              transparent 119px,
              #313244 119px,
              #313244 120px
            )
          `,
          transform: 'perspective(1200px) rotateX(25deg)',
          transformOrigin: 'center top',
          opacity: 0.3,
        }} />

        {/* Static decorations */}
        <RoomDecoration />

        {/* Desk grid */}
        <div style={{
          position: 'relative',
          padding: '50px 16px 16px',
          display: 'grid',
          gridTemplateColumns: `repeat(${COLS}, 130px)`,
          gap: '8px 10px',
          justifyContent: 'center',
        }}>
          {agents.map((agent, i) => (
            <AgentDesk
              key={agent.name}
              agent={agent}
              row={Math.floor(i / COLS)}
              col={i % COLS}
              onClick={setSelected}
            />
          ))}
        </div>
      </div>

      {/* Agent detail drawer */}
      <AgentDetailDrawer
        agent={selected}
        onClose={() => setSelected(null)}
      />
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS (AgentDetailDrawer created in Task 6)

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/AgentRoom.tsx
git commit -m "feat(web): add AgentRoom pseudo-3D container with floor perspective and desk grid"
```

---

### Task 8: Rewrite AgentStatus page to use room view

**Files:**
- Modify: `hermes-web/src/pages/AgentStatus.tsx`

- [ ] **Step 1: Replace AgentStatus page content**
Rewrite `hermes-web/src/pages/AgentStatus.tsx` to:

```typescript
import { Space, Typography } from 'antd';
import { useCallback } from 'react';
import { useAgents } from '../api/client';
import { useWebSocket } from '../api/ws';
import AgentRoom from '../components/AgentRoom';

export default function AgentStatus() {
  const { data, mutate } = useAgents();
  const agents = data?.agents ?? [];

  const onAgentStatus = useCallback(() => {
    mutate();
  }, [mutate]);

  useWebSocket('agent_status', onAgentStatus);

  const idleCount = agents.filter((a) => a.status === 'idle').length;
  const busyCount = agents.filter((a) => a.status === 'busy').length;

  return (
    <div>
      <Space size="large" style={{ marginBottom: 24 }}>
        <Typography.Text style={{ color: '#cdd6f4' }}>Agent 总数: <strong>{agents.length}</strong></Typography.Text>
        <Typography.Text style={{ color: '#f9e2af' }}>忙碌: <strong>{busyCount}</strong></Typography.Text>
        <Typography.Text style={{ color: '#a6e3a1' }}>空闲: <strong>{idleCount}</strong></Typography.Text>
      </Space>

      <AgentRoom agents={agents} />
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Run dev build**
Run:
```bash
cd hermes-web && npx vite build
```
Expected: BUILD PASS

- [ ] **Step 4: Commit**
```bash
git add hermes-web/src/pages/AgentStatus.tsx
git commit -m "feat(web): replace AgentStatus card grid with pseudo-3D room view"
```

---

### Task 9: Create TaskNode custom React Flow node

**Files:**
- Create: `hermes-web/src/components/TaskNode.tsx`

- [ ] **Step 1: Write the TaskNode component**
Create `hermes-web/src/components/TaskNode.tsx`:

```typescript
import { Handle, Position } from '@xyflow/react';
import { Tag, Button, Space, Progress, App } from 'antd';
import type { NodeProps } from '@xyflow/react';
import { postTaskAction, postTaskPriority } from '../api/client';

const statusColors: Record<string, string> = {
  completed: '#a6e3a1',
  in_progress: '#f9e2af',
  pending: '#89b4fa',
  failed: '#f38ba8',
  blocked: '#fab387',
};

const statusLabels: Record<string, string> = {
  completed: '已完成',
  in_progress: '进行中',
  pending: '待处理',
  failed: '失败',
  blocked: '阻塞',
};

export interface TaskNodeData {
  taskId: string;
  title: string;
  status: string;
  role: string;
  progress: number;
  [key: string]: unknown;
}

export default function TaskNode({ data }: NodeProps) {
  const { message } = App.useApp();
  const d = data as unknown as TaskNodeData;
  const accentColor = statusColors[d.status] ?? '#6c7086';
  const isTerminal = d.status === 'completed';

  const handleRetry = async () => {
    try {
      await postTaskAction(d.taskId, 'retry');
      message.success('重试请求已发送');
    } catch {
      message.error('操作失败：后端端点未实现');
    }
  };

  const handleCancel = async () => {
    try {
      await postTaskAction(d.taskId, 'cancel');
      message.success('取消请求已发送');
    } catch {
      message.error('操作失败：后端端点未实现');
    }
  };

  const handlePriority = async () => {
    try {
      await postTaskPriority(d.taskId, 'high');
      message.success('优先级已提升');
    } catch {
      message.error('操作失败：后端端点未实现');
    }
  };

  return (
    <div style={{
      background: '#1e1e2e',
      border: `2px solid ${accentColor}`,
      borderRadius: 8,
      padding: 10,
      minWidth: 180,
      fontSize: 12,
    }}>
      <Handle type="target" position={Position.Left} style={{ background: accentColor }} />

      <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 6 }}>
        <Tag color={accentColor} style={{ margin: 0 }}>
          {statusLabels[d.status] ?? d.status}
        </Tag>
        <span style={{ color: '#cdd6f4', fontWeight: 600, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
          {d.title}
        </span>
      </div>

      {d.role && (
        <div style={{ color: '#6c7086', marginBottom: 4 }}>角色: {d.role}</div>
      )}

      <Progress
        percent={d.progress}
        size="small"
        strokeColor={accentColor}
        trailColor="#313244"
        showInfo
      />

      {!isTerminal && (
        <Space size={4} style={{ marginTop: 6 }}>
          {d.status === 'failed' && (
            <Button size="small" type="link" style={{ color: '#f9e2af', padding: 0, fontSize: 11 }} onClick={handleRetry}>
              重试
            </Button>
          )}
          {(d.status === 'in_progress' || d.status === 'pending') && (
            <>
              <Button size="small" type="link" style={{ color: '#f38ba8', padding: 0, fontSize: 11 }} onClick={handleCancel}>
                取消
              </Button>
              <Button size="small" type="link" style={{ color: '#89b4fa', padding: 0, fontSize: 11 }} onClick={handlePriority}>
                提优先级
              </Button>
            </>
          )}
        </Space>
      )}

      <Handle type="source" position={Position.Right} style={{ background: accentColor }} />
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/TaskNode.tsx
git commit -m "feat(web): add TaskNode custom React Flow node with status, progress, actions"
```

---

### Task 10: Create TaskEdge custom React Flow edge

**Files:**
- Create: `hermes-web/src/components/TaskEdge.tsx`

- [ ] **Step 1: Write the TaskEdge component**
Create `hermes-web/src/components/TaskEdge.tsx`:

```typescript
import { BaseEdge, getSmoothStepPath } from '@xyflow/react';
import type { EdgeProps } from '@xyflow/react';

export default function TaskEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  style,
}: EdgeProps) {
  const d = data as { childStatus?: string; parentStatus?: string } | undefined;
  const childStatus = d?.childStatus ?? 'pending';

  let edgeColor = '#6c7086'; // default gray
  let edgeStyle = { ...style };

  if (childStatus === 'completed') {
    edgeColor = '#a6e3a1';
  } else if (childStatus === 'in_progress') {
    edgeColor = '#89b4fa';
    edgeStyle = {
      ...edgeStyle,
      strokeDasharray: '5 3',
      animation: 'flowDash 0.8s linear infinite',
    };
  } else if (childStatus === 'failed') {
    edgeColor = '#f38ba8';
    edgeStyle = {
      ...edgeStyle,
      strokeDasharray: '4 4',
    };
  }

  const [edgePath] = getSmoothStepPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
    borderRadius: 8,
  });

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={{ ...edgeStyle, stroke: edgeColor, strokeWidth: 2 }} />
      <style>{`
        @keyframes flowDash {
          to { stroke-dashoffset: -8; }
        }
      `}</style>
    </>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/TaskEdge.tsx
git commit -m "feat(web): add TaskEdge custom React Flow edge with status-based coloring"
```

---

### Task 11: Create PipelineDAG React Flow component

**Files:**
- Create: `hermes-web/src/components/PipelineDAG.tsx`

- [ ] **Step 1: Write the PipelineDAG component**
Create `hermes-web/src/components/PipelineDAG.tsx`:

```typescript
import { useCallback, useMemo } from 'react';
import {
  ReactFlow,
  Controls,
  MiniMap,
  Background,
  useNodesState,
  useEdgesState,
} from '@xyflow/react';
import type { Node, Edge } from '@xyflow/react';
import dagre from '@dagrejs/dagre';
import '@xyflow/react/dist/style.css';

import TaskNode from './TaskNode';
import TaskEdge from './TaskEdge';
import type { TaskItem } from '../api/client';

export interface PipelineDAGProps {
  tasks: TaskItem[];
}

const nodeTypes = { task: TaskNode };
const edgeTypes = { task: TaskEdge };

const dagreGraph = new dagre.graphlib.Graph();
dagreGraph.setDefaultEdgeLabel(() => ({}));

function layoutDAG(nodes: Node[], edges: Edge[]): { nodes: Node[]; edges: Edge[] } {
  dagreGraph.setGraph({ rankdir: 'LR', nodesep: 60, ranksep: 120 });

  nodes.forEach((node) => {
    dagreGraph.setNode(node.id, { width: 200, height: 100 });
  });
  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  dagre.layout(dagreGraph);

  const layoutedNodes = nodes.map((node) => {
    const pos = dagreGraph.node(node.id);
    return {
      ...node,
      position: { x: pos.x - 100, y: pos.y - 50 },
    };
  });

  return { nodes: layoutedNodes, edges };
}

function buildGraph(tasks: TaskItem[]): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = tasks.map((t) => ({
    id: t.id,
    type: 'task',
    data: {
      taskId: t.id,
      title: t.title,
      status: t.status,
      role: t.assigned_to ?? '',
      progress: t.progress,
    },
    position: { x: 0, y: 0 },
  }));

  const edges: Edge[] = [];
  const taskMap = new Map(tasks.map((t) => [t.id, t]));

  tasks.forEach((t) => {
    if (t.parent_task_id && taskMap.has(t.parent_task_id)) {
      edges.push({
        id: `${t.parent_task_id}-${t.id}`,
        source: t.parent_task_id,
        target: t.id,
        type: 'task',
        data: { childStatus: t.status },
      });
    }
  });

  return layoutDAG(nodes, edges);
}

export default function PipelineDAG({ tasks }: PipelineDAGProps) {
  const { nodes: initialNodes, edges: initialEdges } = useMemo(() => buildGraph(tasks), [tasks]);

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  // When tasks change, recalculate layout
  const updateLayout = useCallback(() => {
    const { nodes: newNodes, edges: newEdges } = buildGraph(tasks);
    setNodes(newNodes);
    setEdges(newEdges);
  }, [tasks, setNodes, setEdges]);

  useMemo(() => { updateLayout(); }, [updateLayout]);

  const miniMapNodeColor = useCallback((node: Node) => {
    const status = (node.data as { status?: string }).status ?? 'pending';
    const colors: Record<string, string> = {
      completed: '#a6e3a1',
      in_progress: '#f9e2af',
      pending: '#89b4fa',
      failed: '#f38ba8',
      blocked: '#fab387',
    };
    return colors[status] ?? '#6c7086';
  }, []);

  return (
    <div style={{ width: '100%', height: 500 }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        minZoom={0.3}
        maxZoom={2}
        proOptions={{ hideAttribution: true }}
        style={{ background: '#11111b' }}
      >
        <Controls
          style={{ background: '#1e1e2e', borderColor: '#313244' }}
          position="top-left"
        />
        <MiniMap
          nodeColor={miniMapNodeColor}
          style={{ background: '#181825', borderColor: '#313244' }}
          position="bottom-right"
        />
        <Background color="#313244" gap={16} />
      </ReactFlow>
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Commit**
```bash
git add hermes-web/src/components/PipelineDAG.tsx
git commit -m "feat(web): add PipelineDAG React Flow component with dagre layout"
```

---

### Task 12: Rewrite PipelineMonitor page to use DAG

**Files:**
- Modify: `hermes-web/src/pages/PipelineMonitor.tsx`

- [ ] **Step 1: Replace PipelineMonitor page content**
Rewrite `hermes-web/src/pages/PipelineMonitor.tsx` to:

```typescript
import { Typography, Space } from 'antd';
import { useCallback } from 'react';
import { useTasks } from '../api/client';
import { useWebSocket } from '../api/ws';
import PipelineDAG from '../components/PipelineDAG';

export default function PipelineMonitor() {
  const { data, mutate } = useTasks();
  const tasks = data?.tasks ?? [];

  const onPipelineEvent = useCallback(() => {
    mutate();
  }, [mutate]);

  useWebSocket('pipeline_event', onPipelineEvent);

  const completedCount = tasks.filter((t) => t.status === 'completed').length;
  const failedCount = tasks.filter((t) => t.status === 'failed').length;

  return (
    <div>
      <Space size="large" style={{ marginBottom: 24 }}>
        <Typography.Text style={{ color: '#cdd6f4' }}>任务总数: <strong>{tasks.length}</strong></Typography.Text>
        <Typography.Text style={{ color: '#a6e3a1' }}>已完成: <strong>{completedCount}</strong></Typography.Text>
        <Typography.Text style={{ color: '#f38ba8' }}>失败: <strong>{failedCount}</strong></Typography.Text>
      </Space>

      {tasks.length > 0 ? (
        <PipelineDAG tasks={tasks} />
      ) : (
        <Typography.Text type="secondary">暂无任务数据</Typography.Text>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Verify TypeScript compilation**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS

- [ ] **Step 3: Run production build**
Run:
```bash
cd hermes-web && npx vite build
```
Expected: BUILD PASS

- [ ] **Step 4: Commit**
```bash
git add hermes-web/src/pages/PipelineMonitor.tsx
git commit -m "feat(web): replace PipelineMonitor timeline with React Flow DAG"
```

---

### Task 13: Add backend task action endpoints

**Files:**
- Create: `hermes-engine/api/routes/task_action_routes.py`
- Modify: `hermes-engine/api/server.py`

- [ ] **Step 1: Create task action routes**
Create `hermes-engine/api/routes/task_action_routes.py`:

```python
from fastapi import APIRouter, Request
from models.task import TaskStatus, TaskPriority

router = APIRouter(prefix="/api/tasks", tags=["task-actions"])


@router.post("/{task_id}/retry")
async def retry_task(task_id: str, request: Request):
    tasks = request.app.state.tasks
    for task in tasks:
        if task.id == task_id:
            if task.status != TaskStatus.FAILED:
                return {"error": "only failed tasks can be retried"}, 400
            task.status = TaskStatus.PENDING
            task.progress = 0.0
            task.error_message = None
            task.result = None
            task.started_at = None
            task.completed_at = None
            return {"task": task.model_dump()}
    return {"error": "not found"}, 404


@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, request: Request):
    tasks = request.app.state.tasks
    for task in tasks:
        if task.id == task_id:
            if task.status not in (TaskStatus.PENDING, TaskStatus.IN_PROGRESS):
                return {"error": "only pending/in_progress tasks can be cancelled"}, 400
            task.status = TaskStatus.BLOCKED
            return {"task": task.model_dump()}
    return {"error": "not found"}, 404


@router.post("/{task_id}/priority")
async def change_priority(task_id: str, request: Request):
    import json
    body = await request.json()
    priority = body.get("priority", "normal")
    tasks = request.app.state.tasks
    for task in tasks:
        if task.id == task_id:
            task.priority = TaskPriority(priority)
            return {"task": task.model_dump()}
    return {"error": "not found"}, 404
```

- [ ] **Step 2: Write tests for task action endpoints**
Create `hermes-engine/tests/test_task_action_routes.py`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from models.task import Task, TaskStatus, TaskPriority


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
    from api.server import create_app
    application = create_app()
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
async def test_cancel_completed_task(app, sample_tasks):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post("/api/tasks/t3/cancel")
    assert resp.status_code == 400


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
```

- [ ] **Step 3: Register the new router in server.py**
Read `hermes-engine/api/server.py` and add the import and include for the new router. Add after the existing router includes:

```python
from api.routes.task_action_routes import router as task_action_router
```

And in the `create_app` function (or wherever routers are mounted):

```python
app.include_router(task_action_router)
```

- [ ] **Step 4: Run the tests**
Run:
```bash
cd hermes-engine && python -m pytest tests/test_task_action_routes.py -v
```
Expected: all 7 tests PASS

- [ ] **Step 5: Commit**
```bash
git add hermes-engine/api/routes/task_action_routes.py hermes-engine/api/server.py hermes-engine/tests/test_task_action_routes.py
git commit -m "feat(engine): add task action endpoints (retry/cancel/priority) with tests"
```

---

### Task 14: Full integration verification

**Files:**
- No new files

- [ ] **Step 1: Run full TypeScript type check**
Run:
```bash
cd hermes-web && npx tsc --noEmit
```
Expected: PASS, no errors

- [ ] **Step 2: Run production build**
Run:
```bash
cd hermes-web && npx vite build
```
Expected: BUILD PASS

- [ ] **Step 3: Run all backend tests**
Run:
```bash
cd hermes-engine && python -m pytest -v
```
Expected: all tests PASS

- [ ] **Step 4: Start dev server and verify pages load**
Run in one terminal:
```bash
cd hermes-web && npx vite dev
```
Then in browser, verify:
- `http://localhost:5173/agents` — should show AgentRoom (no JS errors in console)
- `http://localhost:5173/pipeline` — should show PipelineDAG (no JS errors in console)

Expected: both pages render without errors. Network errors for API calls are expected (backend not running).

- [ ] **Step 5: Commit any fixes**
If any issues found during verification, fix and commit. If clean, skip this step.
