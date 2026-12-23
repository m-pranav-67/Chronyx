import type {
  ApprovalRequest,
  ExecutionRequest,
  ExecutionResult,
  RecoveryVerification,
  RemediationRecommendation,
  RiskAssessment,
  RollbackRecord,
} from '../../services/remediationApi';

export const mockRecommendation = {
  recommendation_id: 'rec-001',
  incident_id: 'inc-001',
  investigation_id: 'inv-001',
  target_service_id: 'payment-api',
  title: 'Restart payment-api',
  description: 'Restart payment-api to clear degraded connection pool.',
  confidence: 'HIGH',
  status: 'PROPOSED',
  preconditions: ['Replica count >= 2'],
  created_at: '2026-12-22T10:00:00Z',
  updated_at: '2026-12-22T10:00:00Z',
} as unknown as RemediationRecommendation;

export const mockRiskAssessment: RiskAssessment = {
  assessment_id: 'risk-001',
  recommendation_id: 'rec-001',
  incident_id: 'inc-001',
  investigation_id: 'inv-001',
  target_service_id: 'payment-api',
  risk_score: 42,
  risk_level: 'MODERATE',
  impact_scope: {
    target_service_id: 'payment-api',
    direct_dependents: ['checkout-web'],
    transitive_dependents: [],
    total_affected_count: 2,
    criticality_note: 'Moderate blast radius',
  },
  affected_services: ['payment-api', 'checkout-web'],
  potential_failure_modes: ['Brief 502 spike during drain'],
  preconditions: ['Health check endpoint responsive'],
  mitigations: ['Rolling restart'],
  reversibility: 'REVERSIBLE',
  confidence: 'HIGH',
  scoring_breakdown: { blast_radius: 20, action_severity: 22 },
  explanation: 'Moderate risk affecting payment-api and checkout-web.',
  assessed_at: '2026-12-22T10:05:00Z',
};

export const mockApprovalPending = {
  approval_id: 'app-001',
  recommendation_id: 'rec-001',
  incident_id: 'inc-001',
  investigation_id: 'inv-001',
  target_service_id: 'payment-api',
  status: 'PENDING',
  requested_by: 'oncall-sre',
  requested_at: '2026-12-22T10:06:00Z',
  expires_at: '2026-12-22T11:06:00Z',
  decision_reason: null,
  payload_hash: 'sha256:abc123',
} as unknown as ApprovalRequest;

export const mockExecutionQueued = {
  execution_id: 'exec-001',
  recommendation_id: 'rec-001',
  approval_id: 'app-001',
  target_service_id: 'payment-api',
  execution_mode: 'SIMULATION',
  status: 'QUEUED',
  requested_by: 'oncall-sre',
  idempotency_key: 'idem-001',
  created_at: '2026-12-22T10:10:00Z',
} as unknown as ExecutionRequest;

export const mockExecutionResult: ExecutionResult = {
  execution_id: 'exec-001',
  status: 'SUCCEEDED',
  execution_mode: 'SIMULATION',
  adapter_id: 'simulation_adapter',
  output_summary: 'Simulated restart of payment-api completed.',
  structured_result: {},
  error_code: null,
  started_at: '2026-12-22T10:11:00Z',
  completed_at: '2026-12-22T10:11:05Z',
  error_message: null,
  side_effects: [],
  verification_required: true,
};

export const mockRecoveryRecovered: RecoveryVerification = {
  verification_id: 'ver-001',
  execution_id: 'exec-001',
  recommendation_id: 'rec-001',
  incident_id: 'inc-001',
  target_service_id: 'payment-api',
  verification_status: 'RECOVERED',
  evidence_references: ['ev-201'],
  health_before: 'DEGRADED',
  health_after: 'HEALTHY',
  verification_checks: { error_rate_drop: true },
  confidence: 'HIGH',
  explanation: 'Error rate dropped from 18% to 0.2% after remediation.',
  started_at: '2026-12-22T10:21:00Z',
  completed_at: '2026-12-22T10:21:02Z',
};

export const mockRecoveryInconclusive: RecoveryVerification = {
  ...mockRecoveryRecovered,
  verification_id: 'ver-002',
  verification_status: 'INCONCLUSIVE',
  health_after: 'UNKNOWN',
  confidence: 'LOW',
  explanation: 'No telemetry metrics observed within the evaluation window',
};

export const mockRecoveryRegression: RecoveryVerification = {
  ...mockRecoveryRecovered,
  verification_id: 'ver-003',
  verification_status: 'REGRESSION_DETECTED',
  health_after: 'UNAVAILABLE',
  confidence: 'HIGH',
  explanation: 'Error rate increased to 42% after remediation.',
};

export const mockRollback = {
  rollback_id: 'rb-001',
  execution_id: 'exec-001',
  recommendation_id: 'rec-001',
  target_service_id: 'payment-api',
  rollback_status: 'RECOMMENDED',
  approval_id: null,
  created_at: '2026-12-22T10:25:00Z',
  updated_at: '2026-12-22T10:25:00Z',
} as unknown as RollbackRecord;
