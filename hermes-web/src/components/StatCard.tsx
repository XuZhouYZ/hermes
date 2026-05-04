import { Card, Typography } from 'antd';

interface Props {
  label: string;
  value: number | string;
  color?: string;
}

export default function StatCard({ label, value, color }: Props) {
  return (
    <Card style={{ background: '#1e1e2e', border: 'none', textAlign: 'center' }} styles={{ body: { padding: 16 } }}>
      <Typography.Text type="secondary" style={{ fontSize: 12 }}>{label}</Typography.Text>
      <div style={{ fontSize: 28, fontWeight: 700, color: color ?? '#cdd6f4' }}>{value}</div>
    </Card>
  );
}
