import React from 'react';
import { AgentItem } from '../api/client';
import AgentCharacter from './AgentCharacter';

interface AgentDeskProps {
  agent: AgentItem;
  row: number;
  col: number;
  onClick: (agent: AgentItem) => void;
}

// Status color mapping
const statusColors: Record<string, string> = {
  busy: '#f9e2af',
  idle: '#a6e3a1',
  blocked: '#f38ba8',
  offline: '#6c7086',
};

const statusColor = (status: string): string => {
  return statusColors[status] || statusColors.offline;
};

export const AgentDesk: React.FC<AgentDeskProps> = ({ agent, row, col, onClick }) => {
  const baseX = col * 120 + 10;
  const baseY = row * 140 + 10;
  const isBusy = agent.status === 'busy';
  const color = statusColor(agent.status);

  return (
    <div
      onClick={() => onClick(agent)}
      style={{
        position: 'absolute',
        left: baseX,
        top: baseY,
        width: 100,
        height: 120,
        cursor: 'pointer',
        transition: 'transform 0.2s ease',
      }}
      onMouseEnter={(e) => {
        e.currentTarget.style.transform = 'scale(1.05)';
      }}
      onMouseLeave={(e) => {
        e.currentTarget.style.transform = 'scale(1)';
      }}
    >
      {/* Agent Name */}
      <div
        style={{
          fontSize: '10px',
          color: '#cdd6f4',
          whiteSpace: 'nowrap',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          textAlign: 'center',
          marginBottom: '4px',
        }}
      >
        {agent.name}
      </div>

      {/* Desk Surface */}
      <div
        style={{
          position: 'relative',
          width: 100,
          height: 36,
          backgroundColor: '#313244',
          clipPath: 'polygon(0 0, 100% 0, 90% 100%, 10% 100%)',
          boxShadow: '0 4px 6px rgba(0, 0, 0, 0.3)',
        }}
      >
        {/* Computer Screen */}
        <div
          style={{
            position: 'absolute',
            left: '50%',
            top: '50%',
            transform: 'translate(-50%, -50%)',
            width: 36,
            height: 24,
            backgroundColor: '#11111b',
            border: `2px solid ${color}`,
            borderRadius: '2px',
          }}
        />
      </div>

      {/* Desk Legs */}
      <div
        style={{
          position: 'absolute',
          left: '15px',
          top: 36,
          width: 3,
          height: 8,
          backgroundColor: '#313244',
        }}
      />
      <div
        style={{
          position: 'absolute',
          right: '15px',
          top: 36,
          width: 3,
          height: 8,
          backgroundColor: '#313244',
        }}
      />

      {/* Breathing Light */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: 50,
          transform: 'translateX(-50%)',
          width: 8,
          height: 8,
          backgroundColor: color,
          borderRadius: '50%',
          animation: isBusy ? 'pulse 1.5s ease-in-out infinite' : 'none',
        }}
      />

      {/* Agent Character */}
      <div style={{ marginTop: '8px' }}>
        <AgentCharacter role={agent.role} status={agent.status as any} size={28} />
      </div>

      <style>{`
        @keyframes pulse {
          0%, 100% {
            opacity: 1;
            transform: translateX(-50%) scale(1);
          }
          50% {
            opacity: 0.5;
            transform: translateX(-50%) scale(0.8);
          }
        }
      `}</style>
    </div>
  );
};
