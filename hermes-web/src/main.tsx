import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { ConfigProvider, theme } from 'antd';
import { catppuccinMocha } from './theme';
import App from './App';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ConfigProvider theme={{ ...catppuccinMocha, algorithm: theme.darkAlgorithm }}>
      <App />
    </ConfigProvider>
  </StrictMode>,
);
