import { useCallback, useMemo } from 'react';
import {
  ReactFlow,
  Controls,
  MiniMap,
  Background,
  useNodesState,
  useEdgesState,
} from '@xyflow/react';
import type { Node, Edge } from '@xyflow/react';
import dagre from '@dagrejs/dagre';
import '@xyflow/react/dist/style.css';

import TaskNode from './TaskNode';
import TaskEdge from './TaskEdge';
import type { TaskItem } from '../api/client';

export interface PipelineDAGProps {
  tasks: TaskItem[];
}

const nodeTypes = { task: TaskNode };
const edgeTypes = { task: TaskEdge };

function layoutDAG(nodes: Node[], edges: Edge[]): { nodes: Node[]; edges: Edge[] } {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: 'LR', nodesep: 60, ranksep: 120 });

  nodes.forEach((node) => {
    g.setNode(node.id, { width: 200, height: 100 });
  });
  edges.forEach((edge) => {
    g.setEdge(edge.source, edge.target);
  });

  dagre.layout(g);

  const layoutedNodes = nodes.map((node) => {
    const pos = g.node(node.id);
    return {
      ...node,
      position: { x: pos.x - 100, y: pos.y - 50 },
    };
  });

  return { nodes: layoutedNodes, edges };
}

function buildGraph(tasks: TaskItem[]): { nodes: Node[]; edges: Edge[] } {
  const nodes: Node[] = tasks.map((t) => ({
    id: t.id,
    type: 'task',
    data: {
      taskId: t.id,
      title: t.title,
      status: t.status,
      role: t.assigned_to ?? '',
      progress: t.progress,
    },
    position: { x: 0, y: 0 },
  }));

  const edges: Edge[] = [];
  const taskMap = new Map(tasks.map((t) => [t.id, t]));

  tasks.forEach((t) => {
    if (t.parent_task_id && taskMap.has(t.parent_task_id)) {
      edges.push({
        id: `${t.parent_task_id}-${t.id}`,
        source: t.parent_task_id,
        target: t.id,
        type: 'task',
        data: { childStatus: t.status },
      });
    }
  });

  return layoutDAG(nodes, edges);
}

export default function PipelineDAG({ tasks }: PipelineDAGProps) {
  const { nodes: initialNodes, edges: initialEdges } = useMemo(() => buildGraph(tasks), [tasks]);

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  const updateLayout = useCallback(() => {
    const { nodes: newNodes, edges: newEdges } = buildGraph(tasks);
    setNodes(newNodes);
    setEdges(newEdges);
  }, [tasks, setNodes, setEdges]);

  useMemo(() => { updateLayout(); }, [updateLayout]);

  const miniMapNodeColor = useCallback((node: Node) => {
    const status = (node.data as { status?: string }).status ?? 'pending';
    const colors: Record<string, string> = {
      completed: '#a6e3a1',
      in_progress: '#f9e2af',
      pending: '#89b4fa',
      failed: '#f38ba8',
      blocked: '#fab387',
    };
    return colors[status] ?? '#6c7086';
  }, []);

  return (
    <div style={{ width: '100%', height: 500 }}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        minZoom={0.3}
        maxZoom={2}
        proOptions={{ hideAttribution: true }}
        style={{ background: '#11111b' }}
      >
        <Controls
          style={{ background: '#1e1e2e', borderColor: '#313244' }}
          position="top-left"
        />
        <MiniMap
          nodeColor={miniMapNodeColor}
          style={{ background: '#181825', borderColor: '#313244' }}
          position="bottom-right"
        />
        <Background color="#313244" gap={16} />
      </ReactFlow>
    </div>
  );
}
