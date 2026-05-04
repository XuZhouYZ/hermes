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
