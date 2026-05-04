import { useState } from 'react';
import { Layout as AntLayout, Menu, Typography } from 'antd';
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import LiveIndicator from './LiveIndicator';

const { Sider, Header, Content } = AntLayout;

const monitorItems = [
  { key: '/tasks', label: '任务概览', icon: '📊' },
  { key: '/agents', label: 'Agent 状态', icon: '🤖' },
  { key: '/pipeline', label: '管线监控', icon: '🔄' },
];

const analysisItems = [
  { key: '/api-usage', label: 'API 用量', icon: '📡' },
  { key: '/alerts', label: '告警中心', icon: '🔔' },
  { key: '/cost', label: '成本分析', icon: '💰' },
];

const controlItems = [
  { key: '/command', label: '命令面板', icon: '⚡' },
];

const menuItems = [
  { type: 'group' as const, label: '监控', children: monitorItems },
  { type: 'group' as const, label: '分析', children: analysisItems },
  { type: 'group' as const, label: '控制', children: controlItems },
];

export default function Layout() {
  const [collapsed, setCollapsed] = useState(false);
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <AntLayout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        style={{ background: '#181825' }}
        width={180}
      >
        <div style={{ height: 48, display: 'flex', alignItems: 'center', justifyContent: 'center', borderBottom: '1px solid #313244' }}>
          <Typography.Text strong style={{ color: '#89b4fa', fontSize: collapsed ? 14 : 16 }}>
            {collapsed ? '🤖' : '🤖 Hermes'}
          </Typography.Text>
        </div>
        <Menu
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ background: 'transparent', borderRight: 0 }}
          theme="dark"
        />
      </Sider>
      <AntLayout>
        <Header style={{ background: '#1e1e2e', padding: '0 24px', display: 'flex', alignItems: 'center', justifyContent: 'flex-end', borderBottom: '1px solid #313244' }}>
          <LiveIndicator />
        </Header>
        <Content style={{ margin: 24, padding: 24, background: '#11111b', borderRadius: 8, minHeight: 280 }}>
          <Outlet />
        </Content>
      </AntLayout>
    </AntLayout>
  );
}
