import { Table, Progress, Card, Typography } from 'antd';
import { Column } from '@ant-design/charts';
import { useApiUsage } from '../api/client';
import type { ProviderItem } from '../api/client';

export default function ApiUsage() {
  const { data } = useApiUsage();
  const providers = data?.providers ?? [];

  const columns = [
    { title: 'Provider', dataIndex: 'name', key: 'name' },
    { title: '调用次数', dataIndex: 'calls', key: 'calls', sorter: (a: ProviderItem, b: ProviderItem) => a.calls - b.calls },
    {
      title: '成功率',
      dataIndex: 'success_rate',
      key: 'success_rate',
      render: (v: number) => <Progress percent={v} size="small" strokeColor={v >= 95 ? '#a6e3a1' : v >= 80 ? '#f9e2af' : '#f38ba8'} />,
    },
    { title: 'Token 总量', dataIndex: 'total_tokens', key: 'total_tokens', render: (v: number) => v.toLocaleString() },
  ];

  const chartData = providers.map((p) => ({ name: p.name, value: p.calls }));

  const chartConfig = {
    data: chartData,
    xField: 'name',
    yField: 'value',
    colorField: 'name',
    style: { fill: '#89b4fa' },
    axis: {
      x: { label: { style: { fill: '#cdd6f4' } } },
      y: { label: { style: { fill: '#cdd6f4' } } },
    },
    theme: 'dark' as const,
    height: 300,
  };

  return (
    <div>
      <Card style={{ background: '#1e1e2e', border: 'none', marginBottom: 24 }}>
        <Table
          dataSource={providers}
          columns={columns}
          rowKey="name"
          pagination={false}
          style={{ background: 'transparent' }}
        />
      </Card>
      <Card style={{ background: '#1e1e2e', border: 'none' }}>
        <Typography.Title level={5} style={{ color: '#cdd6f4', marginBottom: 16 }}>调用次数对比</Typography.Title>
        <Column {...chartConfig} />
      </Card>
    </div>
  );
}
