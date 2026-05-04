export default function RoomDecoration() {
  return (
    <div
      style={{
        position: 'absolute',
        inset: 0,
        pointerEvents: 'none',
      }}
    >
      {/* Sofa + Coffee Table - left side lounge area */}
      <svg
        viewBox="0 0 200 120"
        width="200"
        height="120"
        style={{
          position: 'absolute',
          left: '20px',
          bottom: '80px',
        }}
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Sofa back */}
        <rect x="10" y="10" width="180" height="35" rx="5" fill="#45475a" />
        {/* Sofa seat */}
        <rect x="10" y="45" width="180" height="30" rx="3" fill="#585b70" />
        {/* Sofa left arm */}
        <rect x="0" y="35" width="15" height="45" rx="3" fill="#45475a" />
        {/* Sofa right arm */}
        <rect x="185" y="35" width="15" height="45" rx="3" fill="#45475a" />
        {/* Coffee table */}
        <rect x="60" y="85" width="80" height="25" rx="2" fill="#a6adc8" fillOpacity={0.5} />
        {/* Table legs */}
        <rect x="65" y="110" width="4" height="10" fill="#a6adc8" fillOpacity={0.3} />
        <rect x="131" y="110" width="4" height="10" fill="#a6adc8" fillOpacity={0.3} />
      </svg>

      {/* Plant 1 - bottom-right corner (largest) */}
      <svg
        viewBox="0 0 80 120"
        width="80"
        height="120"
        style={{
          position: 'absolute',
          right: '20px',
          bottom: '20px',
        }}
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Pot */}
        <path
          d="M15,80 L25,110 L55,110 L65,80 Z"
          fill="#fab387"
        />
        <rect x="10" y="75" width="60" height="8" rx="2" fill="#fab387" />
        {/* Leaves */}
        <ellipse cx="40" cy="70" rx="15" ry="25" fill="#a6e3a1" transform="rotate(-20, 40, 70)" />
        <ellipse cx="40" cy="65" rx="12" ry="30" fill="#a6e3a1" transform="rotate(0, 40, 65)" />
        <ellipse cx="40" cy="70" rx="15" ry="25" fill="#a6e3a1" transform="rotate(20, 40, 70)" />
        <ellipse cx="30" cy="75" rx="10" ry="20" fill="#a6e3a1" transform="rotate(-40, 30, 75)" />
        <ellipse cx="50" cy="75" rx="10" ry="20" fill="#a6e3a1" transform="rotate(40, 50, 75)" />
      </svg>

      {/* Plant 2 - top-right corner (medium) */}
      <svg
        viewBox="0 0 60 90"
        width="60"
        height="90"
        style={{
          position: 'absolute',
          right: '30px',
          top: '20px',
        }}
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Pot */}
        <path
          d="M12,60 L20,82 L40,82 L48,60 Z"
          fill="#fab387"
        />
        <rect x="8" y="56" width="44" height="6" rx="1.5" fill="#fab387" />
        {/* Leaves */}
        <ellipse cx="30" cy="52" rx="12" ry="20" fill="#a6e3a1" transform="rotate(-15, 30, 52)" />
        <ellipse cx="30" cy="48" rx="10" ry="24" fill="#a6e3a1" transform="rotate(0, 30, 48)" />
        <ellipse cx="30" cy="52" rx="12" ry="20" fill="#a6e3a1" transform="rotate(15, 30, 52)" />
        <ellipse cx="22" cy="55" rx="8" ry="16" fill="#a6e3a1" transform="rotate(-30, 22, 55)" />
        <ellipse cx="38" cy="55" rx="8" ry="16" fill="#a6e3a1" transform="rotate(30, 38, 55)" />
      </svg>

      {/* Plant 3 - middle-left between desks (smallest) */}
      <svg
        viewBox="0 0 40 60"
        width="40"
        height="60"
        style={{
          position: 'absolute',
          left: '280px',
          top: '180px',
        }}
        xmlns="http://www.w3.org/2000/svg"
      >
        {/* Pot */}
        <path
          d="M8,40 L14,54 L26,54 L32,40 Z"
          fill="#fab387"
        />
        <rect x="5" y="37" width="30" height="4" rx="1" fill="#fab387" />
        {/* Leaves */}
        <ellipse cx="20" cy="34" rx="8" ry="14" fill="#a6e3a1" transform="rotate(-10, 20, 34)" />
        <ellipse cx="20" cy="31" rx="6" ry="17" fill="#a6e3a1" transform="rotate(0, 20, 31)" />
        <ellipse cx="20" cy="34" rx="8" ry="14" fill="#a6e3a1" transform="rotate(10, 20, 34)" />
        <ellipse cx="14" cy="36" rx="5" ry="11" fill="#a6e3a1" transform="rotate(-25, 14, 36)" />
        <ellipse cx="26" cy="36" rx="5" ry="11" fill="#a6e3a1" transform="rotate(25, 26, 36)" />
      </svg>

      {/* Whiteboard - top-center wall */}
      <div
        style={{
          position: 'absolute',
          left: '50%',
          top: '20px',
          transform: 'translateX(-50%)',
          width: '240px',
          height: '140px',
          backgroundColor: '#313244',
          border: '3px solid #45475a',
          borderRadius: '4px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <span
          style={{
            color: '#6c7086',
            fontSize: '18px',
            fontWeight: '600',
            letterSpacing: '1px',
          }}
        >
          Team Status
        </span>
      </div>

      {/* Floor mat - left bottom lounge area */}
      <div
        style={{
          position: 'absolute',
          left: '10px',
          bottom: '60px',
          width: '220px',
          height: '160px',
          backgroundColor: '#313244',
          opacity: 0.3,
          borderRadius: '8px',
        }}
      />
    </div>
  );
}
