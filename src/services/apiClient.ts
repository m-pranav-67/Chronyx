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

export type RuntimeHealthState = 'UNKNOWN' | 'HEALTHY' | 'DEGRADED' | 'UNAVAILABLE';

export interface HealthEvidenceItem {
  evidence_type: string;
  source: string;
  observed_value: number | string | null;
  threshold: number | string | null;
  timestamp: string;
  rule: string;
  explanation: string;
  record_id: string | null;
}

export interface RuntimeHealthEvaluation {
  service_id: string;
  status: RuntimeHealthState;
  evaluated_at: string;
  last_observed_at: string | null;
  evidence_count: number;
  reason: string;
  evidence: HealthEvidenceItem[];
  staleness_seconds: number | null;
  evaluation_version: string;
}

export type DependencyClassification = 'OBSERVED' | 'DECLARED_ONLY' | 'UNVERIFIED';

export interface RuntimeDependencyRecord {
  source_service_id: string;
  target_service_id: string;
  relationship_type: string;
  evidence_type: string;
  classification: DependencyClassification;
  first_observed_at: string | null;
  last_observed_at: string | null;
  observation_count: number;
  trace_ids: string[];
  span_ids: string[];
  evidence_summary: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  limit: number;
  offset: number;
  returned_count: number;
  has_more: boolean;
}

export interface MetricSample {
  id: string;
  service_id: string;
  metric_name: string;
  metric_value: number;
  unit: string;
  timestamp: string;
  source: string;
  resource_attributes: Record<string, unknown>;
  metric_attributes: Record<string, unknown>;
}

export interface MetricBucket {
  bucket_start: string;
  value: number;
  sample_count: number;
}

export interface MetricAggregationResponse {
  service_id: string;
  metric_name: string;
  aggregation: string;
  interval_seconds: number;
  unit: string | null;
  buckets: MetricBucket[];
  start_time: string | null;
  end_time: string | null;
}

export interface TraceRecord {
  trace_id: string;
  root_service_id: string | null;
  start_time: string;
  end_time: string;
  duration_ms: number;
  status: string;
  span_count: number;
}

export interface SpanRecord {
  trace_id: string;
  span_id: string;
  parent_span_id: string | null;
  service_id: string;
  operation_name: string;
  start_time: string;
  end_time: string;
  duration_ms: number;
  status: string;
  span_kind: string;
  attributes: Record<string, unknown>;
}

export interface TraceDetailResponse {
  trace: TraceRecord;
  spans: SpanRecord[];
  failed_span_count: number;
}

export interface LogRecord {
  id: string;
  service_id: string;
  timestamp: string;
  severity: string;
  message: string;
  trace_id: string | null;
  span_id: string | null;
  attributes: Record<string, unknown>;
}

export interface ServiceTelemetrySummaryResponse {
  service_id: string;
  name: string;
  type: string;
  health: RuntimeHealthEvaluation | null;
  recent_metrics: MetricSample[];
  recent_traces: TraceRecord[];
  recent_logs: LogRecord[];
  dependencies: RuntimeDependencyRecord[];
  last_telemetry_at: string | null;
}

export type IncidentSeverity = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW';
export type IncidentStatus =
  | 'OPEN'
  | 'INVESTIGATING'
  | 'ROOT_CAUSE_IDENTIFIED'
  | 'RESOLVED'
  | 'FALSE_POSITIVE';

export interface Incident {
  incident_id: string;
  title: string;
  description: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  affected_services: string[];
  trigger_source: string;
  started_at: string;
  detected_at: string;
  updated_at: string;
  resolved_at: string | null;
  evidence_refs: string[];
  metadata: Record<string, unknown>;
}

export type InvestigationStatus =
  | 'PENDING'
  | 'RUNNING'
  | 'PARTIALLY_COMPLETED'
  | 'COMPLETED'
  | 'FAILED';

export type StageStatus = 'PENDING' | 'RUNNING' | 'COMPLETED' | 'SKIPPED' | 'FAILED';

export interface StageExecutionRecord {
  stage_name: string;
  status: StageStatus;
  started_at: string | null;
  completed_at: string | null;
  evidence_refs: string[];
  warnings: string[];
  error: string | null;
  output_summary: Record<string, unknown>;
}

export type CandidateClassification =
  | 'ROOT_CAUSE'
  | 'CONTRIBUTING_FACTOR'
  | 'IMPACTED_SERVICE'
  | 'CORRELATED_SYMPTOM';

export type ConfidenceLevel = 'HIGH' | 'MODERATE' | 'LOW' | 'INCONCLUSIVE';

export interface RCACandidate {
  candidate_id: string;
  service_id: string;
  candidate_type: string;
  classification: CandidateClassification;
  score: number;
  confidence: ConfidenceLevel;
  scoring_breakdown: Record<string, number>;
  supporting_evidence_ids: string[];
  contradicting_evidence_ids: string[];
  explanation: string;
  limitations: string[];
}

export interface PropagationPath {
  source_service: string;
  destination_service: string;
  ordered_path: string[];
  relationship_type: 'OBSERVED' | 'DECLARED_ONLY';
  evidence_ids: string[];
}

export interface RCAInvestigationResult {
  incident_id: string;
  investigation_id: string;
  investigated_at: string;
  investigation_window: { start_time: string; end_time: string };
  primary_root_cause: RCACandidate | null;
  ranked_candidates: RCACandidate[];
  affected_services: string[];
  probable_propagation_path: PropagationPath[];
  supporting_evidence: string[];
  contradicting_evidence: string[];
  overall_confidence: ConfidenceLevel;
  investigation_warnings: string[];
}

export interface InvestigationRecord {
  investigation_id: string;
  incident_id: string;
  status: InvestigationStatus;
  current_stage: string | null;
  stages: StageExecutionRecord[];
  started_at: string;
  completed_at: string | null;
  rca_result: RCAInvestigationResult | null;
  warnings: string[];
  error: string | null;
}

export interface InvestigateResponse {
  investigation_id: string;
  incident_id: string;
  status: InvestigationStatus;
  current_stage: string | null;
  started_at: string;
}

export interface CorrelatedEvidenceItem {
  evidence_id: string;
  incident_id: string;
  evidence_type: string;
  service_id: string;
  timestamp: string;
  source_record_id: string;
  description: string;
  observed_value: number | string | null;
  severity: string;
  correlation_reason: string;
  reliability: 'HIGH' | 'MEDIUM' | 'LOW';
  metadata: Record<string, unknown>;
}

export interface EvidenceCollection {
  incident_id: string;
  window: { start_time: string; end_time: string };
  affected_services: string[];
  relevant_services: string[];
  items: CorrelatedEvidenceItem[];
  counts_by_type: Record<string, number>;
  missing_data_indicators: string[];
  warnings: string[];
}

export interface RCAGraphResponse {
  investigation_id: string;
  nodes: Array<{ id: string; name: string; type: string; role: string }>;
  edges: Array<{ source: string; target: string; type: string }>;
  primary_root_cause: RCACandidate | null;
  affected_services: string[];
  propagation_paths: PropagationPath[];
}

export interface RCATimelineEvent {
  timestamp: string;
  event_type: string;
  description: string;
  source_ref: string;
  service_id: string | null;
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
    const method = (init?.method ?? 'GET').toUpperCase();
    const headers = new Headers(init?.headers);
    if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method) && typeof document !== 'undefined') {
      const match = document.cookie
        .split('; ')
        .find((row) => row.startsWith('chronyx_csrf='));
      if (match) {
        headers.set('X-CSRF-Token', decodeURIComponent(match.split('=')[1] ?? ''));
      }
    }
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      credentials: 'include',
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

  getRuntimeHealth: (): Promise<RuntimeHealthEvaluation[]> =>
    requestJson<RuntimeHealthEvaluation[]>('/telemetry/health'),

  evaluateRuntimeHealth: (): Promise<RuntimeHealthEvaluation[]> =>
    requestJson<RuntimeHealthEvaluation[]>('/telemetry/health/evaluate', { method: 'POST' }),

  getRuntimeDependencies: (): Promise<RuntimeDependencyRecord[]> =>
    requestJson<RuntimeDependencyRecord[]>('/telemetry/dependencies'),

  getMetrics: (params?: { service_id?: string; metric_name?: string; limit?: number }): Promise<PaginatedResponse<MetricSample>> => {
    const qs = new URLSearchParams();
    if (params?.service_id) qs.set('service_id', params.service_id);
    if (params?.metric_name) qs.set('metric_name', params.metric_name);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return requestJson<PaginatedResponse<MetricSample>>(`/telemetry/metrics${q ? `?${q}` : ''}`);
  },

  getMetricAggregation: (params: {
    service_id: string;
    metric_name: string;
    aggregation?: string;
    interval?: number;
  }): Promise<MetricAggregationResponse> => {
    const qs = new URLSearchParams({
      service_id: params.service_id,
      metric_name: params.metric_name,
      aggregation: params.aggregation ?? 'avg',
      interval: String(params.interval ?? 60),
    });
    return requestJson<MetricAggregationResponse>(`/telemetry/metrics/aggregate?${qs.toString()}`);
  },

  getTraces: (params?: { service_id?: string; limit?: number }): Promise<PaginatedResponse<TraceRecord>> => {
    const qs = new URLSearchParams();
    if (params?.service_id) qs.set('service_id', params.service_id);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return requestJson<PaginatedResponse<TraceRecord>>(`/telemetry/traces${q ? `?${q}` : ''}`);
  },

  getTraceDetail: (traceId: string): Promise<TraceDetailResponse> =>
    requestJson<TraceDetailResponse>(`/telemetry/traces/${encodeURIComponent(traceId)}`),

  getTraceLogs: (traceId: string): Promise<PaginatedResponse<LogRecord>> =>
    requestJson<PaginatedResponse<LogRecord>>(`/telemetry/traces/${encodeURIComponent(traceId)}/logs`),

  getLogs: (params?: {
    service_id?: string;
    severity?: string;
    search?: string;
    limit?: number;
  }): Promise<PaginatedResponse<LogRecord>> => {
    const qs = new URLSearchParams();
    if (params?.service_id) qs.set('service_id', params.service_id);
    if (params?.severity) qs.set('severity', params.severity);
    if (params?.search) qs.set('search', params.search);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return requestJson<PaginatedResponse<LogRecord>>(`/telemetry/logs${q ? `?${q}` : ''}`);
  },

  getServiceSummary: (serviceId: string): Promise<ServiceTelemetrySummaryResponse> =>
    requestJson<ServiceTelemetrySummaryResponse>(`/telemetry/services/${encodeURIComponent(serviceId)}/summary`),

  listIncidents: (params?: { status?: string; severity?: string; limit?: number }): Promise<PaginatedResponse<Incident>> => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set('status', params.status);
    if (params?.severity) qs.set('severity', params.severity);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return requestJson<PaginatedResponse<Incident>>(`/incidents${q ? `?${q}` : ''}`);
  },

  detectIncidents: (): Promise<Incident[]> =>
    requestJson<Incident[]>('/incidents/detect', { method: 'POST' }),

  getRcaHealth: (): Promise<{ status: string; components: Record<string, unknown> }> =>
    requestJson<{ status: string; components: Record<string, unknown> }>('/rca/health'),

  startInvestigation: (incidentId: string): Promise<InvestigateResponse> =>
    requestJson<InvestigateResponse>('/rca/investigate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ incident_id: incidentId }),
    }),

  listInvestigations: (params?: { incident_id?: string; status?: string; limit?: number }): Promise<PaginatedResponse<InvestigationRecord>> => {
    const qs = new URLSearchParams();
    if (params?.incident_id) qs.set('incident_id', params.incident_id);
    if (params?.status) qs.set('status', params.status);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return requestJson<PaginatedResponse<InvestigationRecord>>(`/rca/investigations${q ? `?${q}` : ''}`);
  },

  getInvestigation: (investigationId: string): Promise<InvestigationRecord> =>
    requestJson<InvestigationRecord>(`/rca/investigations/${encodeURIComponent(investigationId)}`),

  getInvestigationEvidence: (investigationId: string): Promise<EvidenceCollection> =>
    requestJson<EvidenceCollection>(`/rca/investigations/${encodeURIComponent(investigationId)}/evidence`),

  getInvestigationGraph: (investigationId: string): Promise<RCAGraphResponse> =>
    requestJson<RCAGraphResponse>(`/rca/investigations/${encodeURIComponent(investigationId)}/graph`),

  getInvestigationTimeline: (investigationId: string): Promise<RCATimelineEvent[]> =>
    requestJson<RCATimelineEvent[]>(`/rca/investigations/${encodeURIComponent(investigationId)}/timeline`),
};
