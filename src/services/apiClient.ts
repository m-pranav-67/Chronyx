/**
 * Chronyx Frontend API Client
 *
 * Connects the React frontend to the FastAPI backend documented in docs/api-contract.md.
 */

export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export interface ServiceStatus {
  connected: boolean;
  baseUrl: string | null;
  message: string;
}

export interface HealthResponse {
  status: string;
  app: string;
  product: string;
  version: string;
  environment: string;
  timestamp: string;
  inventory: {
    service_count: number;
  };
}

export interface ServiceDependencyRef {
  target: string;
  type: string;
}

export interface DiscoveredService {
  id: string;
  name: string;
  type: string;
  ports: number[];
  dependencies: ServiceDependencyRef[];
  status: 'unknown' | 'healthy' | 'degraded' | 'unhealthy';
}

export interface ParseConfigResponse {
  discovered_count: number;
  services: DiscoveredService[];
  unknown_dependencies: Record<string, string[]>;
}

export interface GraphNode {
  id: string;
  name: string;
  type: string;
  status: string;
}

export interface GraphEdge {
  source: string;
  target: string;
  type: string;
}

export interface DependencyGraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  total_nodes: number;
  total_edges: number;
  cycles: string[][];
  missing_dependencies: Record<string, string[]>;
  metadata: {
    node_count: number;
    edge_count: number;
    isolated_count: number;
    is_dag: boolean;
  };
}

export interface ServiceGraphDetailsResponse {
  service_id: string;
  name: string;
  status: string;
  direct_dependencies: string[];
  transitive_dependencies: string[];
  dependent_services: string[];
  transitive_dependents: string[];
  reachable_dependencies: string[];
  is_isolated: boolean;
}

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function requestJson<T>(
  path: string,
  init?: RequestInit,
  timeoutMs = 5000
): Promise<T> {
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      signal: controller.signal,
    });
    if (!response.ok) {
      let detail = `Request failed with status ${response.status}`;
      try {
        const errBody = (await response.json()) as { detail?: string };
        if (errBody.detail) {
          detail = errBody.detail;
        }
      } catch {
        // Ignore non-JSON error bodies
      }
      throw new ApiError(response.status, detail);
    }
    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError(408, `Request timed out after ${timeoutMs}ms`);
    }
    throw err;
  } finally {
    window.clearTimeout(timeoutId);
  }
}

export const chronyxApi = {
  getStatus: (): ServiceStatus => ({
    connected: true,
    baseUrl: API_BASE_URL,
    message: `Configured for Chronyx FastAPI backend at ${API_BASE_URL}`,
  }),

  getHealth: (): Promise<HealthResponse> => requestJson<HealthResponse>('/health'),

  getServices: (): Promise<DiscoveredService[]> =>
    requestJson<DiscoveredService[]>('/discovery/services'),

  parseConfig: (yamlContent: string): Promise<ParseConfigResponse> =>
    requestJson<ParseConfigResponse>('/discovery/parse', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ yaml_content: yamlContent }),
    }),

  parseConfigFile: (file: File): Promise<ParseConfigResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    return requestJson<ParseConfigResponse>('/discovery/parse', {
      method: 'POST',
      body: formData,
    });
  },

  getGraph: (): Promise<DependencyGraphResponse> =>
    requestJson<DependencyGraphResponse>('/graph'),

  getServiceGraphDetails: (serviceId: string): Promise<ServiceGraphDetailsResponse> =>
    requestJson<ServiceGraphDetailsResponse>(`/graph/${encodeURIComponent(serviceId)}`),
};
