import type {
  DependencyGraphResponse,
  GraphEdge,
  GraphNode as BackendGraphNode,
  ServiceGraphDetailsResponse,
} from '../../services/apiClient';

export type { DependencyGraphResponse, GraphEdge, BackendGraphNode, ServiceGraphDetailsResponse };

export type HighlightRole =
  | 'selected'
  | 'direct_dependency'
  | 'transitive_dependency'
  | 'direct_dependent'
  | 'transitive_dependent'
  | 'none';

export interface CustomServiceNodeData extends Record<string, unknown> {
  id: string;
  name: string;
  type: string;
  status: string;
  highlightRole: HighlightRole;
}
