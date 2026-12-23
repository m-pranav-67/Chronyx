/**
 * Chronyx Phase 4 Remediation API Client
 *
 * Connects to /api/v1/remediation/* endpoints on the FastAPI backend.
 */

import { API_BASE_URL, ApiError, type PaginatedResponse } from './apiClient';

export type ActionCategory =
  | 'SERVICE_RESTART'
  | 'SERVICE_SCALE'
  | 'DEPENDENCY_INVESTIGATION'
  | 'CONFIGURATION_RESTORE'
  | 'RESOURCE_RECOVERY'
  | 'MANUAL_INVESTIGATION';

export type Reversibility =
  | 'REVERSIBLE'
  | 'PARTIALLY_REVERSIBLE'
  | 'IRREVERSIBLE'
  | 'UNKNOWN';

export type RecommendationStatus = 'PROPOSED' | 'SUPERSEDED' | 'DISMISSED';
export type RiskLevel = 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL';
export type ApprovalStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'CANCELLED' | 'EXPIRED';
export type ExecutionMode = 'SIMULATION' | 'CONTROLLED';
export type ExecutionStatus =
  | 'QUEUED'
  | 'VALIDATING'
  | 'REJECTED'
  | 'SIMULATED'
  | 'RUNNING'
  | 'SUCCEEDED'
  | 'FAILED'
  | 'CANCELLED'
  | 'TIMED_OUT'
  | 'INCONCLUSIVE';

export type RecoveryStatus =
  | 'PENDING'
  | 'VERIFYING'
  | 'RECOVERED'
  | 'NOT_RECOVERED'
  | 'PARTIALLY_RECOVERED'
  | 'INCONCLUSIVE'
  | 'REGRESSION_DETECTED';

export type RollbackStatus =
  | 'NOT_REQUIRED'
  | 'RECOMMENDED'
  | 'PENDING_APPROVAL'
  | 'APPROVED'
  | 'EXECUTION_PENDING'
  | 'EXECUTING'
  | 'SUCCEEDED'
  | 'FAILED'
  | 'CANCELLED'
  | 'INCONCLUSIVE';

export interface RemediationRecommendation {
  recommendation_id: string;
  incident_id: string;
  investigation_id: string;
  target_service_id: string;
  action_category: ActionCategory;
  title: string;
  description: string;
  supporting_evidence_ids: string[];
  expected_outcome: string;
  preconditions: string[];
  potential_side_effects: string[];
  confidence: string;
  reversibility: Reversibility;
  status: RecommendationStatus;
  created_at: string;
  updated_at: string;
}

export interface RiskAssessment {
  assessment_id: string;
  recommendation_id: string;
  incident_id: string;
  investigation_id: string;
  target_service_id: string;
  risk_score: number;
  risk_level: RiskLevel;
  impact_scope: {
    target_service_id: string;
    direct_dependents: string[];
    transitive_dependents: string[];
    total_affected_count: number;
    criticality_note: string;
  };
  affected_services: string[];
  potential_failure_modes: string[];
  preconditions: string[];
  mitigations: string[];
  reversibility: Reversibility;
  confidence: string;
  scoring_breakdown: Record<string, number>;
  explanation: string;
  assessed_at: string;
}

export interface ApprovalRequest {
  approval_id: string;
  recommendation_id: string;
  incident_id: string;
  investigation_id: string;
  risk_assessment_id: string;
  target_service_id: string;
  action_category: string;
  requested_by: string;
  requested_at: string;
  expires_at: string;
  status: ApprovalStatus;
  recommendation_snapshot: Record<string, unknown>;
  risk_assessment_snapshot: Record<string, unknown>;
  payload_hash: string;
  decision_by: string | null;
  decision_at: string | null;
  decision_reason: string | null;
  created_at: string;
  updated_at: string;
}

export interface ExecutionRequest {
  execution_id: string;
  recommendation_id: string;
  approval_id: string;
  risk_assessment_id: string;
  target_service_id: string;
  action_category: string;
  execution_mode: ExecutionMode;
  requested_by: string;
  requested_at: string;
  status: ExecutionStatus;
  idempotency_key: string;
  approved_payload_hash: string;
  adapter_id: string;
  preflight_result: {
    passed: boolean;
    checks: Record<string, boolean>;
    failures: string[];
    checked_at: string;
  } | null;
  created_at: string;
  updated_at: string;
}

export interface ExecutionResult {
  execution_id: string;
  status: ExecutionStatus;
  started_at: string;
  completed_at: string;
  adapter_id: string;
  execution_mode: ExecutionMode;
  output_summary: string;
  structured_result: Record<string, unknown>;
  error_code: string | null;
  error_message: string | null;
  side_effects: string[];
  verification_required: boolean;
}

export interface RecoveryVerification {
  verification_id: string;
  execution_id: string;
  recommendation_id: string;
  incident_id: string;
  target_service_id: string;
  verification_status: RecoveryStatus;
  evidence_references: string[];
  health_before: string;
  health_after: string;
  verification_checks: Record<string, boolean>;
  confidence: string;
  explanation: string;
  started_at: string;
  completed_at: string;
}

export interface RollbackRecord {
  rollback_id: string;
  execution_id: string;
  recommendation_id: string;
  target_service_id: string;
  reason: string;
  trigger: string;
  rollback_status: RollbackStatus;
  supporting_evidence_ids: string[];
  proposed_action: string;
  approval_id: string | null;
  rollback_execution_id: string | null;
  created_at: string;
  updated_at: string;
}

async function reqJson<T>(path: string, init?: RequestInit): Promise<T> {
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
  const resp = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  });
  if (!resp.ok) {
    let detail = `Request failed (${resp.status})`;
    try {
      const err = (await resp.json()) as { detail?: string };
      if (err.detail) detail = err.detail;
    } catch {
      // ignore
    }
    throw new ApiError(resp.status, detail);
  }
  return (await resp.json()) as T;
}

export const remediationApi = {
  listRecommendations: (params?: { status?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set('status', params.status);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return reqJson<PaginatedResponse<RemediationRecommendation>>(
      `/remediation/recommendations${q ? `?${q}` : ''}`
    );
  },

  getRecommendation: (id: string) =>
    reqJson<RemediationRecommendation>(`/remediation/recommendations/${encodeURIComponent(id)}`),

  assessRisk: (recommendationId: string) =>
    reqJson<RiskAssessment>(
      `/remediation/recommendations/${encodeURIComponent(recommendationId)}/assess-risk`,
      { method: 'POST' }
    ),

  getRisk: (recommendationId: string) =>
    reqJson<RiskAssessment>(
      `/remediation/recommendations/${encodeURIComponent(recommendationId)}/risk`
    ),

  listApprovals: (params?: { status?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set('status', params.status);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return reqJson<PaginatedResponse<ApprovalRequest>>(
      `/remediation/approvals${q ? `?${q}` : ''}`
    );
  },

  createApproval: (recommendationId: string, requestedBy: string) =>
    reqJson<ApprovalRequest>('/remediation/approvals', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ recommendation_id: recommendationId, requested_by: requestedBy }),
    }),

  approve: (approvalId: string, decisionBy: string, reason = 'Approved by operator') =>
    reqJson<ApprovalRequest>(`/remediation/approvals/${encodeURIComponent(approvalId)}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision_by: decisionBy, reason }),
    }),

  reject: (approvalId: string, decisionBy: string, reason: string) =>
    reqJson<ApprovalRequest>(`/remediation/approvals/${encodeURIComponent(approvalId)}/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ decision_by: decisionBy, reason }),
    }),

  listExecutions: (params?: { status?: string; limit?: number }) => {
    const qs = new URLSearchParams();
    if (params?.status) qs.set('status', params.status);
    if (params?.limit) qs.set('limit', String(params.limit));
    const q = qs.toString();
    return reqJson<PaginatedResponse<ExecutionRequest>>(
      `/remediation/executions${q ? `?${q}` : ''}`
    );
  },

  createExecution: (recommendationId: string, requestedBy: string, mode: ExecutionMode = 'SIMULATION') =>
    reqJson<ExecutionRequest>('/remediation/executions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        recommendation_id: recommendationId,
        requested_by: requestedBy,
        execution_mode: mode,
        adapter_id: mode === 'SIMULATION' ? 'simulation-adapter' : 'controlled-adapter',
      }),
    }),

  runExecution: (executionId: string) =>
    reqJson<ExecutionResult>(`/remediation/executions/${encodeURIComponent(executionId)}/run`, {
      method: 'POST',
    }),

  verifyRecovery: (executionId: string) =>
    reqJson<RecoveryVerification>(
      `/remediation/executions/${encodeURIComponent(executionId)}/verify-recovery`,
      { method: 'POST' }
    ),

  listRecoveries: (limit = 50) =>
    reqJson<PaginatedResponse<RecoveryVerification>>(`/remediation/recovery-verifications?limit=${limit}`),

  listRollbacks: (limit = 50) =>
    reqJson<PaginatedResponse<RollbackRecord>>(`/remediation/rollbacks?limit=${limit}`),
};
