import { BaseEdge, getSmoothStepPath } from '@xyflow/react';
import type { EdgeProps } from '@xyflow/react';

export default function TaskEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  style,
}: EdgeProps) {
  const d = data as { childStatus?: string } | undefined;
  const childStatus = d?.childStatus ?? 'pending';

  let edgeColor = '#6c7086';
  let edgeStyle: React.CSSProperties = { ...style };

  if (childStatus === 'completed') {
    edgeColor = '#a6e3a1';
  } else if (childStatus === 'in_progress') {
    edgeColor = '#89b4fa';
    edgeStyle = {
      ...edgeStyle,
      strokeDasharray: '5 3',
      animation: 'flowDash 0.8s linear infinite',
    };
  } else if (childStatus === 'failed') {
    edgeColor = '#f38ba8';
    edgeStyle = {
      ...edgeStyle,
      strokeDasharray: '4 4',
    };
  }

  const [edgePath] = getSmoothStepPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
    sourcePosition,
    targetPosition,
    borderRadius: 8,
  });

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={{ ...edgeStyle, stroke: edgeColor, strokeWidth: 2 }} />
      <style>{`
        @keyframes flowDash {
          to { stroke-dashoffset: -8; }
        }
      `}</style>
    </>
  );
}
