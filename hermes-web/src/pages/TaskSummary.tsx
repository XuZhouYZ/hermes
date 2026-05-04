import { Row, Col, Tag, Progress, Select, Typography, Card, Space, Table } from 'antd';
import { useCallback, useState } from 'react';
import StatCard from '../components/StatCard';
import { useTasksSummary, useTasks } from '../api/client';
import { useWebSocket } from '../api/ws';

const statusTagColor: Record<string, string> = {
  completed: 'success',
  in_progress: 'warning',
  failed: 'error',
  pending: 'default',
};

const statusLabel: Record<string, string> = {
  completed: '已完成',
  in_progress: '进行中',
  failed: '失败',
  pending: '待处理',
};

export default function TaskSummary() {
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const { data: summaryData, mutate: mutateSummary } = useTasksSummary();
  const { data: tasksData, mutate: mutateTasks } = useTasks(statusFilter);

  const onTaskUpdate = useCallback(() => {
    mutateSummary();
    mutateTasks();
  }, [mutateSummary, mutateTasks]);

  useWebSocket('task_update', onTaskUpdate);

  const byStatus = summaryData?.by_status ?? {};

  const columns = [
    { title: '标题', dataIndex: 'title', key: 'title', ellipsis: true as const },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (s: string) => <Tag color={statusTagColor[s] ?? 'default'}>{statusLabel[s] ?? s}</Tag>,
    },
    { title: '分配角色', dataIndex: 'assigned_to', key: 'assigned_to', render: (v: string | null) => v ?? '-' },
    {
      title: '进度',
      dataIndex: 'progress',
      key: 'progress',
      render: (v: number) => <Progress percent={Math.round(v * 100)} size="small" />,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (v: string) => v ? new Date(v).toLocaleString('zh-CN') : '-',
    },
  ];

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <StatCard label="总任务" value={summaryData?.total ?? 0} color="#a6e3a1" />
        </Col>
        <Col span={6}>
          <StatCard label="进行中" value={byStatus['in_progress'] ?? 0} color="#f9e2af" />
        </Col>
        <Col span={6}>
          <StatCard label="已完成" value={byStatus['completed'] ?? 0} color="#89b4fa" />
        </Col>
        <Col span={6}>
          <StatCard label="失败" value={byStatus['failed'] ?? 0} color="#f38ba8" />
        </Col>
      </Row>

      <Card style={{ background: '#1e1e2e', border: 'none', marginBottom: 24 }}>
        <Space style={{ marginBottom: 16 }}>
          <Typography.Text style={{ color: '#cdd6f4' }}>筛选:</Typography.Text>
          <Select
            placeholder="按状态筛选"
            allowClear
            style={{ width: 150 }}
            value={statusFilter}
            onChange={setStatusFilter}
            options={[
              { label: '进行中', value: 'in_progress' },
              { label: '已完成', value: 'completed' },
              { label: '失败', value: 'failed' },
              { label: '待处理', value: 'pending' },
            ]}
          />
        </Space>
        <Table
          dataSource={tasksData?.tasks ?? []}
          columns={columns}
          rowKey="id"
          pagination={{ pageSize: 10 }}
          style={{ background: 'transparent' }}
        />
      </Card>
    </div>
  );
}
