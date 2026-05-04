import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { lazy, Suspense } from 'react';
import { Spin } from 'antd';
import Layout from './components/Layout';

const TaskSummary = lazy(() => import('./pages/TaskSummary'));
const AgentStatus = lazy(() => import('./pages/AgentStatus'));
const PipelineMonitor = lazy(() => import('./pages/PipelineMonitor'));
const ApiUsage = lazy(() => import('./pages/ApiUsage'));
const Alerts = lazy(() => import('./pages/Alerts'));
const CostAnalysis = lazy(() => import('./pages/CostAnalysis'));
const CommandPanel = lazy(() => import('./pages/CommandPanel'));

function PageLoader() {
  return (
    <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', minHeight: 200 }}>
      <Spin size="large" />
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<PageLoader />}>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<Navigate to="/tasks" replace />} />
            <Route path="/tasks" element={<TaskSummary />} />
            <Route path="/agents" element={<AgentStatus />} />
            <Route path="/pipeline" element={<PipelineMonitor />} />
            <Route path="/api-usage" element={<ApiUsage />} />
            <Route path="/alerts" element={<Alerts />} />
            <Route path="/cost" element={<CostAnalysis />} />
            <Route path="/command" element={<CommandPanel />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
