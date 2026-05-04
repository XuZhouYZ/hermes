import { Input, Button, Timeline, Tag, Typography, Space, Card } from 'antd';
import { useState, useCallback } from 'react';
import { usePipelineEvents } from '../api/client';
import { useWebSocket } from '../api/ws';
import type { PipelineEventItem } from '../api/client';

const eventTypeColor: Record<string, string> = {
  'pipeline:start': '#89b4fa',
  'task:assign': '#a6e3a1',
  heartbeat: '#6c7086',
  complete: '#a6e3a1',
  escalate: '#f38ba8',
  'runner:escalate': '#f38ba8',
};

export default function PipelineMonitor() {
  const [taskId, setTaskId] = useState('');
  const [queryId, setQueryId] = useState<string | null>(null);
  const { data } = usePipelineEvents(queryId);
  const [liveEvents, setLiveEvents] = useState<PipelineEventItem[]>([]);

  const onPipelineEvent = useCallback((msg: unknown) => {
    const m = msg as { parent_task_id?: string; event_type?: string; source?: string; target?: string; timestamp?: string };
    if (m.parent_task_id === queryId) {
      setLiveEvents((prev) => [
        ...prev,
        {
          event_type: m.event_type ?? '',
          source: m.source ?? '',
          target: m.target ?? '',
          payload: '',
          timestamp: m.timestamp ?? new Date().toISOString(),
        },
      ]);
    }
  }, [queryId]);

  useWebSocket('pipeline_event', onPipelineEvent);

  const events = [...(data?.events ?? []), ...liveEvents];

  const handleQuery = () => {
    setLiveEvents([]);
    setQueryId(taskId.trim() || null);
  };

  return (
    <div>
      <Space.Compact style={{ marginBottom: 24 }}>
        <Input
          placeholder="输入 task_id 查询管线事件"
          value={taskId}
          onChange={(e) => setTaskId(e.target.value)}
          onPressEnter={handleQuery}
          style={{ width: 360, background: '#1e1e2e', borderColor: '#313244', color: '#cdd6f4' }}
        />
        <Button type="primary" onClick={handleQuery}>查询</Button>
      </Space.Compact>

      {events.length > 0 && (
        <Typography.Text type="secondary" style={{ marginLeft: 16 }}>
          事件总数: {events.length}
        </Typography.Text>
      )}

      <Card style={{ background: '#1e1e2e', border: 'none' }}>
        <Timeline
          items={events.map((e, i) => ({
            key: i,
            color: eventTypeColor[e.event_type] ?? '#6c7086',
            children: (
              <div>
                <Tag color={eventTypeColor[e.event_type] ?? 'default'}>{e.event_type}</Tag>
                <Typography.Text style={{ color: '#cdd6f4' }}>
                  {e.source} → {e.target}
                </Typography.Text>
                <Typography.Text type="secondary" style={{ marginLeft: 12, fontSize: 12 }}>
                  {e.timestamp}
                </Typography.Text>
              </div>
            ),
          }))}
        />
        {events.length === 0 && queryId && (
          <Typography.Text type="secondary">未找到该任务的管线事件</Typography.Text>
        )}
      </Card>
    </div>
  );
}
