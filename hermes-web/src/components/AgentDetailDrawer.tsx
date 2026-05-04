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
