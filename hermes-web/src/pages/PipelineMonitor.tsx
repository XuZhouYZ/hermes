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
