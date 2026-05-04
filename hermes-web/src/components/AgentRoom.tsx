import { useState } from 'react';
import { AgentDesk } from './AgentDesk';
import RoomDecoration from './RoomDecoration';
import AgentDetailDrawer from './AgentDetailDrawer';
import type { AgentItem } from '../api/client';

export interface AgentRoomProps {
  agents: AgentItem[];
}

export default function AgentRoom({ agents }: AgentRoomProps) {
  const [selected, setSelected] = useState<AgentItem | null>(null);
  const COLS = 5;

  return (
    <div style={{ position: 'relative' }}>
      {/* Wall layer (no transform) */}
      <div style={{
        position: 'absolute',
        inset: 0,
        height: 50,
        background: 'linear-gradient(180deg, #1e1e2e 0%, #181825 100%)',
        borderRadius: '8px 8px 0 0',
      }} />

      {/* Floor layer (perspective transform) */}
      <div style={{
        position: 'relative',
        minHeight: 400,
        background: 'linear-gradient(180deg, #181825 0%, #1e1e2e 100%)',
        borderRadius: 8,
        overflow: 'hidden',
        border: '1px solid #313244',
      }}>
        {/* Floor plane with perspective */}
        <div style={{
          position: 'absolute',
          inset: 0,
          background: `
            repeating-linear-gradient(
              90deg,
              transparent,
              transparent 139px,
              #313244 139px,
              #313244 140px
            ),
            repeating-linear-gradient(
              0deg,
              transparent,
              transparent 119px,
              #313244 119px,
              #313244 120px
            )
          `,
          transform: 'perspective(1200px) rotateX(25deg)',
          transformOrigin: 'center top',
          opacity: 0.3,
        }} />

        {/* Static decorations */}
        <RoomDecoration />

        {/* Desk grid */}
        <div style={{
          position: 'relative',
          padding: '50px 16px 16px',
          display: 'grid',
          gridTemplateColumns: `repeat(${COLS}, 130px)`,
          gap: '8px 10px',
          justifyContent: 'center',
        }}>
          {agents.map((agent, i) => (
            <AgentDesk
              key={agent.name}
              agent={agent}
              row={Math.floor(i / COLS)}
              col={i % COLS}
              onClick={setSelected}
            />
          ))}
        </div>
      </div>

      {/* Agent detail drawer */}
      <AgentDetailDrawer
        agent={selected}
        onClose={() => setSelected(null)}
      />
    </div>
  );
}
