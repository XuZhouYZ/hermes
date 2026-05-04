import useSWR from 'swr';

const API_BASE = '/api';

async function fetcher<T>(url: string): Promise<T> {
  const res = await fetch(`${API_BASE}${url}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export function useTasksSummary() {
  return useSWR<{ total: number; by_status: Record<string, number>; daily_trend: unknown[] }>(
    '/dashboard/tasks/summary',
    fetcher,
    { refreshInterval: 30000 },
  );
}

export function useAgents() {
  return useSWR<{ agents: AgentItem[] }>(
    '/dashboard/agents',
    fetcher,
    { refreshInterval: 15000 },
  );
}

export function usePipelineEvents(taskId: string | null) {
  return useSWR<{ task_id: string; events: PipelineEventItem[] }>(
    taskId ? `/dashboard/pipelines/${taskId}` : null,
    fetcher,
  );
}

export function useApiUsage() {
  return useSWR<{ providers: ProviderItem[] }>(
    '/dashboard/api-usage',
    fetcher,
  );
}

export function useAlerts() {
  return useSWR<{ alerts: AlertItem[] }>(
    '/dashboard/alerts',
    fetcher,
    { refreshInterval: 30000 },
  );
}

export function useCost() {
  return useSWR<{ monthly: CostItem[] }>(
    '/dashboard/cost',
    fetcher,
  );
}

export function useMode() {
  return useSWR<{ mode: string }>(
    '/hermes/mode',
    fetcher,
  );
}

export async function postCommand(command: string, deadlineHours: number): Promise<unknown> {
  const res = await fetch(`${API_BASE}/hermes/command`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ command, deadline_hours: deadlineHours }),
  });
  if (!res.ok) throw new Error(`Command failed: ${res.status}`);
  return res.json();
}

export async function postMode(mode: string): Promise<{ mode: string }> {
  const res = await fetch(`${API_BASE}/hermes/mode`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode }),
  });
  if (!res.ok) throw new Error(`Mode switch failed: ${res.status}`);
  return res.json();
}

export interface AgentItem {
  name: string;
  role: string;
  status: string;
  current_task_id: string | null;
  capabilities: string;
}

export interface PipelineEventItem {
  event_type: string;
  source: string;
  target: string;
  payload: string;
  timestamp: string;
}

export interface ProviderItem {
  name: string;
  calls: number;
  success_rate: number;
  total_tokens: number;
}

export interface AlertItem {
  type: string;
  task_id: string;
  message: string;
  timestamp: string;
}

export interface CostItem {
  provider: string;
  calls: number;
  tokens: number;
  estimated_cost: number;
}

export interface TaskItem {
  id: string;
  title: string;
  status: string;
  priority: string;
  assigned_to: string | null;
  progress: number;
  parent_task_id: string | null;
  created_at: string;
}

export function useTasks(status?: string) {
  const query = status ? `?status=${status}` : '';
  return useSWR<{ tasks: TaskItem[] }>(
    `/tasks${query}`,
    fetcher,
  );
}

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
