import { List, Tag, Typography, Badge, Card, App } from 'antd';
import { useCallback, useState } from 'react';
import { useAlerts } from '../api/client';
import { useWebSocket } from '../api/ws';
import type { AlertItem } from '../api/client';

const alertTagColor: Record<string, string> = {
  task_failed: 'error',
  escalate: 'warning',
  api_failure: 'warning',
};

const alertLabelMap: Record<string, string> = {
  task_failed: '任务失败',
  escalate: '任务升级',
  api_failure: 'API 故障',
};

export default function Alerts() {
  const { data } = useAlerts();
  const [liveAlerts, setLiveAlerts] = useState<AlertItem[]>([]);
  const allAlerts = [...liveAlerts, ...(data?.alerts ?? [])];
  const { message } = App.useApp();

  const onAlert = useCallback((msg: unknown) => {
    const m = msg as AlertItem;
    setLiveAlerts((prev) => [m, ...prev]);
    const label = alertLabelMap[m.type] ?? m.type;
    message.warning(`新告警: ${label} — ${m.message}`);
  }, []);

  useWebSocket('alert', onAlert);

  return (
    <div>
      <Badge count={allAlerts.length} style={{ marginBottom: 24 }}>
        <Typography.Title level={4} style={{ color: '#cdd6f4', margin: 0 }}>告警中心</Typography.Title>
      </Badge>

      <Card style={{ background: '#1e1e2e', border: 'none', marginTop: 16 }}>
        <List
          dataSource={allAlerts}
          renderItem={(item) => (
            <List.Item style={{ borderBottom: '1px solid #313244' }}>
              <List.Item.Meta
                title={
                  <span>
                    <Tag color={alertTagColor[item.type] ?? 'default'}>{alertLabelMap[item.type] ?? item.type}</Tag>
                    <Typography.Text type="secondary" style={{ fontSize: 12 }}>任务: {item.task_id}</Typography.Text>
                  </span>
                }
                description={
                  <Typography.Text style={{ color: '#cdd6f4' }}>{item.message}</Typography.Text>
                }
              />
              <Typography.Text type="secondary" style={{ fontSize: 12 }}>{item.timestamp}</Typography.Text>
            </List.Item>
          )}
          locale={{ emptyText: '暂无告警' }}
        />
      </Card>
    </div>
  );
}
