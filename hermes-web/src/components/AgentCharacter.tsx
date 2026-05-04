import { useEffect, useState } from 'react';

type AgentStatus = 'idle' | 'busy' | 'blocked' | 'offline';

interface Props {
  role: string;
  status: AgentStatus;
  size?: number;
}

interface RoleConfig {
  iconPaths: string[];
  color: string;
}

const ROLE_CONFIGS: Record<string, RoleConfig> = {
  script_writer: {
    iconPaths: [
      'M0,-1.2 L0.25,-0.9 L0.25,0.7 L0,1.2 L-0.25,0.7 L-0.25,-0.9 Z',
    ],
    color: '#89b4fa',
  },
  creative: {
    iconPaths: [
      'M0,-1.2 C0.65,-1.2 1,-0.6 1,0 C1,0.5 0.55,0.85 0.3,1 L0.3,1.3 L-0.3,1.3 L-0.3,1 C-0.55,0.85 -1,0.5 -1,0 C-1,-0.6 -0.65,-1.2 0,-1.2 Z',
    ],
    color: '#cba6f7',
  },
  designer: {
    iconPaths: [
      'M-0.15,-1.2 L0.15,-1.2 L0.15,-0.2 L0.4,0 L0.4,1.2 L-0.4,1.2 L-0.4,0 L-0.15,-0.2 Z',
    ],
    color: '#f38ba8',
  },
  voice: {
    iconPaths: [
      'M0,-1.2 C0.55,-1.2 0.75,-0.6 0.75,-0.1 C0.75,0.4 0.55,0.7 0,0.7 C-0.55,0.7 -0.75,0.4 -0.75,-0.1 C-0.75,-0.6 -0.55,-1.2 0,-1.2 Z',
      'M-0.05,0.7 L0.05,0.7 L0.05,1.1 L0.35,1.15 L0.35,1.3 L-0.35,1.3 L-0.35,1.15 L-0.05,1.1 Z',
    ],
    color: '#a6e3a1',
  },
  editor: {
    iconPaths: [
      'M-0.5,-1.2 L0.5,0.8 L0.2,1.2 L-0.5,-0.8 Z',
      'M0.5,-1.2 L-0.5,0.8 L-0.2,1.2 L0.5,-0.8 Z',
    ],
    color: '#f9e2af',
  },
  publisher: {
    iconPaths: [
      'M-0.7,-0.1 L0,-1.2 L0.7,-0.1 Z',
      'M-0.1,-0.1 L0.1,-0.1 L0.1,1.3 L-0.1,1.3 Z',
    ],
    color: '#94e2d5',
  },
  data_analyst: {
    iconPaths: [
      'M-0.8,1.2 L-0.8,0.2 L-0.35,0.2 L-0.35,1.2 Z',
      'M-0.15,1.2 L-0.15,-0.4 L0.3,-0.4 L0.3,1.2 Z',
      'M0.5,1.2 L0.5,0.4 L0.95,0.4 L0.95,1.2 Z',
    ],
    color: '#fab387',
  },
  project_manager: {
    iconPaths: [
      'M-0.8,-1.15 L0.8,-1.15 L0.8,1.15 L-0.8,1.15 Z',
      'M-0.25,-1.45 L0.25,-1.45 L0.25,-0.85 L-0.25,-0.85 Z',
    ],
    color: '#b4befe',
  },
  developer: {
    iconPaths: [
      'M-0.9,-1 L0.9,-1 L0.9,0.5 L-0.9,0.5 Z',
      'M-0.2,0.7 L0.2,0.7 L0.05,1.2 L-0.05,1.2 Z',
    ],
    color: '#74c7ec',
  },
  generalist: {
    iconPaths: [
      'M0,-1.2 L0.3,-0.4 L1.1,-0.4 L0.5,0.15 L0.7,1 L0,0.55 L-0.7,1 L-0.5,0.15 L-1.1,-0.4 L-0.3,-0.4 Z',
    ],
    color: '#cdd6f4',
  },
  ceo: {
    iconPaths: [
      'M0,-1.2 L0.3,-0.6 L0.15,1 L0,1.3 L-0.15,1 L-0.3,-0.6 Z',
    ],
    color: '#f5c2e7',
  },
  hermes: {
    iconPaths: [
      'M-0.8,1.2 L-0.8,-0.2 L-0.4,-1.2 L0,-0.3 L0.4,-1.2 L0.8,-0.2 L0.8,1.2 Z',
    ],
    color: '#89dceb',
  },
};

const DEFAULT_CONFIG: RoleConfig = ROLE_CONFIGS.generalist;

const STANDING_BODY_PATH = 'M12.5,11.5 Q12,16 12.5,19 Q13,22 14,22 L18,22 Q19,22 19.5,19 Q20,16 19.5,11.5 Z';
const SEATED_BODY_PATH = 'M12.5,11.5 Q12,14 12.5,16 Q13,18 14,18 L18,18 Q19,18 19.5,16 Q20,14 19.5,11.5 Z';

export default function AgentCharacter({ role, status, size = 32 }: Props) {
  const config = ROLE_CONFIGS[role] ?? DEFAULT_CONFIG;
  const [offset, setOffset] = useState({ x: 0, y: 0 });
  const [bodyVariant, setBodyVariant] = useState<'standing' | 'resting'>('standing');

  useEffect(() => {
    if (status !== 'idle') {
      setOffset({ x: 0, y: 0 });
      setBodyVariant('standing');
      return;
    }
    const id = setInterval(() => {
      setOffset({
        x: Math.random() * 40 - 20,
        y: Math.random() * 20 - 10,
      });
      if (Math.random() > 0.5) {
        setBodyVariant(prev => prev === 'standing' ? 'resting' : 'standing');
      }
    }, 8000 + Math.random() * 4000);
    return () => clearInterval(id);
  }, [status]);

  const isBusy = status === 'busy';
  const isIdle = status === 'idle';
  const bodyPath = isBusy ? SEATED_BODY_PATH : STANDING_BODY_PATH;
  const leanAngle = bodyVariant === 'resting' && isIdle ? 5 : 0;

  const wrapperStyle: React.CSSProperties = {
    display: 'inline-block',
    transition: isIdle ? 'transform 3s ease-in-out' : 'none',
    transform: isIdle ? `translate(${offset.x}px, ${offset.y}px)` : undefined,
    opacity: status === 'offline' ? 0.4 : 1,
  };

  return (
    <div style={wrapperStyle}>
      <svg
        viewBox="8 2 16 28"
        width={size}
        height={Math.round(size * 1.75)}
        xmlns="http://www.w3.org/2000/svg"
      >
        <g transform={leanAngle !== 0 ? `rotate(${leanAngle}, 16, 28)` : undefined}>
          {/* Head circle */}
          <circle cx={16} cy={8} r={3.5} fill={config.color} />
          {/* Head icon */}
          <g transform="translate(16, 3.8)">
            {config.iconPaths.map((d, i) => (
              <path key={i} d={d} fill="#1e1e2e" />
            ))}
          </g>
          {/* Eyes */}
          <circle cx={14.5} cy={8.2} r={0.35} fill="#1e1e2e" />
          <circle cx={17.5} cy={8.2} r={0.35} fill="#1e1e2e" />
          {/* Body */}
          <path d={bodyPath} fill={config.color} />
          {/* Legs */}
          {isBusy ? (
            <>
              <path d="M14.5,18 L12,21 L10.5,21" stroke={config.color} strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" fill="none" />
              <path d="M17.5,18 L20,21 L21.5,21" stroke={config.color} strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round" fill="none" />
            </>
          ) : (
            <>
              <path d="M14.5,22 L14,27.5" stroke={config.color} strokeWidth={1.5} strokeLinecap="round" fill="none" />
              <path d="M17.5,22 L18,27.5" stroke={config.color} strokeWidth={1.5} strokeLinecap="round" fill="none" />
            </>
          )}
          {/* Arms (busy only) */}
          {isBusy && (
            <>
              <path d="M12.5,14 L9.5,16.5" stroke={config.color} strokeWidth={1.2} strokeLinecap="round" fill="none" />
              <path d="M19.5,14 L22.5,16.5" stroke={config.color} strokeWidth={1.2} strokeLinecap="round" fill="none" />
            </>
          )}
        </g>
      </svg>
    </div>
  );
}
