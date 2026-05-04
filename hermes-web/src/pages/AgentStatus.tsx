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
