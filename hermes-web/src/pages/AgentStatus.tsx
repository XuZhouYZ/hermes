import { Row, Col, Card, Tag, Typography, Space } from 'antd';
import { useCallback } from 'react';
import { useAgents } from '../api/client';
import { useWebSocket } from '../api/ws';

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

      <Row gutter={[16, 16]}>
        {agents.map((agent) => (
          <Col xs={24} sm={12} md={8} lg={6} key={agent.name}>
            <Card
              style={{ background: '#1e1e2e', border: 'none' }}
              styles={{ body: { padding: 16 } }}
            >
              <Typography.Text strong style={{ color: '#cdd6f4', fontSize: 16 }}>{agent.name}</Typography.Text>
              <div style={{ marginTop: 8 }}>
                <Tag color={agent.role === 'ceo' ? '#89b4fa' : '#cba6f7'}>{agent.role}</Tag>
                <Tag color={statusColorMap[agent.status] ?? '#6c7086'}>{statusLabelMap[agent.status] ?? agent.status}</Tag>
              </div>
              {agent.current_task_id && (
                <Typography.Text type="secondary" style={{ fontSize: 12, display: 'block', marginTop: 8 }}>
                  当前任务: {agent.current_task_id}
                </Typography.Text>
              )}
              {agent.capabilities && (
                <Typography.Paragraph
                  type="secondary"
                  style={{ fontSize: 12, marginTop: 8, marginBottom: 0 }}
                  ellipsis={{ rows: 2 }}
                >
                  {agent.capabilities}
                </Typography.Paragraph>
              )}
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  );
}
