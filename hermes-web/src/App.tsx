import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/tasks" replace />} />
        <Route path="/tasks" element={<div>TaskSummary</div>} />
        <Route path="/agents" element={<div>AgentStatus</div>} />
        <Route path="/pipeline" element={<div>PipelineMonitor</div>} />
        <Route path="/api-usage" element={<div>ApiUsage</div>} />
        <Route path="/alerts" element={<div>Alerts</div>} />
        <Route path="/cost" element={<div>CostAnalysis</div>} />
        <Route path="/command" element={<div>CommandPanel</div>} />
      </Routes>
    </BrowserRouter>
  );
}
