import { Table, Card, Typography, Row, Col } from 'antd';
import { Pie } from '@ant-design/charts';
import { useCost } from '../api/client';
import StatCard from '../components/StatCard';

export default function CostAnalysis() {
  const { data } = useCost();
  const monthly = data?.monthly ?? [];

  const totalCost = monthly.reduce((sum, m) => sum + m.estimated_cost, 0);

  const columns = [
    { title: 'Provider', dataIndex: 'provider', key: 'provider' },
    { title: '调用次数', dataIndex: 'calls', key: 'calls' },
    { title: 'Token 数', dataIndex: 'tokens', key: 'tokens', render: (v: number) => v.toLocaleString() },
    { title: '估算成本 (USD)', dataIndex: 'estimated_cost', key: 'estimated_cost', render: (v: number) => `$${v.toFixed(4)}` },
  ];

  const pieData = monthly.map((m) => ({ provider: m.provider, value: m.estimated_cost }));

  const pieConfig = {
    data: pieData,
    angleField: 'value',
    colorField: 'provider',
    theme: 'dark' as const,
    height: 300,
    label: {
      text: (d: { provider: string }) => d.provider,
    },
  };

  return (
    <div>
      <Row gutter={16} style={{ marginBottom: 24 }}>
        <Col span={6}>
          <StatCard label="本月总估算成本 (USD)" value={`$${totalCost.toFixed(4)}`} color="#89b4fa" />
        </Col>
      </Row>

      <Card style={{ background: '#1e1e2e', border: 'none', marginBottom: 24 }}>
        <Table
          dataSource={monthly}
          columns={columns}
          rowKey="provider"
          pagination={false}
          style={{ background: 'transparent' }}
        />
      </Card>

      <Card style={{ background: '#1e1e2e', border: 'none' }}>
        <Typography.Title level={5} style={{ color: '#cdd6f4', marginBottom: 16 }}>成本占比</Typography.Title>
        <Pie {...pieConfig} />
      </Card>
    </div>
  );
}
