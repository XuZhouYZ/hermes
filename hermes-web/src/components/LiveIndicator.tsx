import { DotChartOutlined } from '@ant-design/icons';
import { Badge, Tooltip } from 'antd';
import { useEffect, useState } from 'react';
import { dashboardWS } from '../api/ws';

type Status = 'connected' | 'disconnected' | 'connecting';

export default function LiveIndicator() {
  const [status, setStatus] = useState<Status>('disconnected');

  useEffect(() => {
    const onStatus = (data: unknown) => {
      const d = data as { connected: boolean };
      setStatus(d.connected ? 'connected' : 'disconnected');
    };
    dashboardWS.on('_status', onStatus);
    if (dashboardWS.connected) setStatus('connected');
    return () => { dashboardWS.off('_status', onStatus); };
  }, []);

  const colorMap: Record<Status, string> = {
    connected: '#a6e3a1',
    connecting: '#f9e2af',
    disconnected: '#f38ba8',
  };
  const labelMap: Record<Status, string> = {
    connected: '已连接',
    connecting: '重连中',
    disconnected: '已断开',
  };

  return (
    <Tooltip title={`WebSocket ${labelMap[status]}`}>
      <Badge color={colorMap[status]} dot style={{ fontSize: 10 }}>
        <DotChartOutlined style={{ fontSize: 18, color: '#cdd6f4' }} />
      </Badge>
    </Tooltip>
  );
}
