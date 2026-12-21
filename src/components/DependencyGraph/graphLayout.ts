import type { Node, Edge } from '@xyflow/react';
import { MarkerType } from '@xyflow/react';
import type {
  CustomServiceNodeData,
  DependencyGraphResponse,
  HighlightRole,
  ServiceGraphDetailsResponse,
} from './types';

const HORIZONTAL_SPACING = 280;
const VERTICAL_SPACING = 140;

export function buildFlowElements(
  graphData: DependencyGraphResponse,
  selectedDetails: ServiceGraphDetailsResponse | null
): { nodes: Node<CustomServiceNodeData>[]; edges: Edge[] } {
  const nodeIds = graphData.nodes.map((n) => n.id);
  const inDegree = new Map<string, number>();
  const adjacency = new Map<string, string[]>();

  for (const id of nodeIds) {
    inDegree.set(id, 0);
    adjacency.set(id, []);
  }

  for (const edge of graphData.edges) {
    if (adjacency.has(edge.source) && inDegree.has(edge.target)) {
      adjacency.get(edge.source)!.push(edge.target);
      inDegree.set(edge.target, (inDegree.get(edge.target) ?? 0) + 1);
    }
  }

  // Deterministic BFS layering (handles DAGs, cycles, and disconnected/isolated nodes)
  const level = new Map<string, number>();
  const queue: string[] = [];

  for (const id of nodeIds) {
    if ((inDegree.get(id) ?? 0) === 0) {
      level.set(id, 0);
      queue.push(id);
    }
  }

  while (queue.length > 0) {
    const current = queue.shift()!;
    const currentLevel = level.get(current) ?? 0;
    for (const next of adjacency.get(current) ?? []) {
      if (!level.has(next)) {
        level.set(next, currentLevel + 1);
        queue.push(next);
      }
    }
  }

  // Assign any remaining cyclic nodes deterministically
  for (const id of nodeIds) {
    if (!level.has(id)) {
      level.set(id, 0);
    }
  }

  const columns = new Map<number, string[]>();
  for (const id of nodeIds) {
    const col = level.get(id) ?? 0;
    if (!columns.has(col)) columns.set(col, []);
    columns.get(col)!.push(id);
  }

  const positions = new Map<string, { x: number; y: number }>();
  for (const [col, ids] of columns.entries()) {
    ids.forEach((id, rowIdx) => {
      positions.set(id, {
        x: col * HORIZONTAL_SPACING + 40,
        y: rowIdx * VERTICAL_SPACING + 40,
      });
    });
  }

  const getRole = (id: string): HighlightRole => {
    if (!selectedDetails) return 'none';
    if (selectedDetails.service_id === id) return 'selected';
    if (selectedDetails.direct_dependencies.includes(id)) return 'direct_dependency';
    if (selectedDetails.dependent_services.includes(id)) return 'direct_dependent';
    if (selectedDetails.transitive_dependencies.includes(id)) return 'transitive_dependency';
    if (selectedDetails.transitive_dependents.includes(id)) return 'transitive_dependent';
    return 'none';
  };

  const nodes: Node<CustomServiceNodeData>[] = graphData.nodes.map((n) => ({
    id: n.id,
    type: 'serviceNode',
    position: positions.get(n.id) ?? { x: 40, y: 40 },
    data: {
      id: n.id,
      name: n.name,
      type: n.type,
      status: n.status,
      highlightRole: getRole(n.id),
    },
  }));

  const edges: Edge[] = graphData.edges.map((e, idx) => ({
    id: `${e.source}->${e.target}-${idx}`,
    source: e.source,
    target: e.target,
    label: e.type,
    animated:
      selectedDetails !== null &&
      (e.source === selectedDetails.service_id || e.target === selectedDetails.service_id),
    markerEnd: {
      type: MarkerType.ArrowClosed,
      color: '#168BFF',
    },
    style: {
      stroke:
        selectedDetails !== null &&
        (e.source === selectedDetails.service_id || e.target === selectedDetails.service_id)
          ? '#38BDF8'
          : '#475569',
      strokeWidth: 2,
    },
    labelStyle: { fill: '#94A3B8', fontSize: 10 },
    labelBgStyle: { fill: '#0B111A', fillOpacity: 0.85 },
  }));

  return { nodes, edges };
}
