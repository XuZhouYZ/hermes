import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { ConfigProvider, theme, App as AntApp } from 'antd';
import { catppuccinMocha } from './theme';
import App from './App';
import { dashboardWS } from './api/ws';

dashboardWS.connect(`${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/dashboard`);

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ConfigProvider theme={{ ...catppuccinMocha, algorithm: theme.darkAlgorithm }}>
      <AntApp>
        <App />
      </AntApp>
    </ConfigProvider>
  </StrictMode>,
);
