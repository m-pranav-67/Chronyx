import { http, HttpResponse } from 'msw';
import {
  mockApprovalPending,
  mockExecutionQueued,
  mockExecutionResult,
  mockRecommendation,
  mockRecoveryRecovered,
  mockRiskAssessment,
  mockRollback,
} from '../fixtures/remediationFixtures';

export const remediationHandlers = [
  http.get('*/api/v1/remediation/recommendations', () =>
    HttpResponse.json({
      items: [mockRecommendation],
      total: 1,
      limit: 50,
      offset: 0,
    }),
  ),
  http.get('*/api/v1/remediation/recommendations/:id', ({ params }) =>
    HttpResponse.json({
      ...mockRecommendation,
      recommendation_id: String(params.id),
    }),
  ),
  http.get('*/api/v1/remediation/recommendations/:id/risk', () =>
    HttpResponse.json(mockRiskAssessment),
  ),
  http.post('*/api/v1/remediation/recommendations/:id/assess-risk', () =>
    HttpResponse.json(mockRiskAssessment),
  ),
  http.get('*/api/v1/remediation/approvals', () =>
    HttpResponse.json({
      items: [mockApprovalPending],
      total: 1,
      limit: 50,
      offset: 0,
    }),
  ),
  http.post('*/api/v1/remediation/approvals', () =>
    HttpResponse.json(mockApprovalPending, { status: 201 }),
  ),
  http.post('*/api/v1/remediation/approvals/:id/approve', ({ params }) =>
    HttpResponse.json({
      ...mockApprovalPending,
      approval_id: String(params.id),
      status: 'APPROVED',
      approved_by: 'frontend-operator',
      decided_at: '2026-12-22T10:08:00Z',
    }),
  ),
  http.post('*/api/v1/remediation/approvals/:id/reject', ({ params }) =>
    HttpResponse.json({
      ...mockApprovalPending,
      approval_id: String(params.id),
      status: 'REJECTED',
      decision_reason: 'Too risky during peak traffic',
      decided_at: '2026-12-22T10:08:00Z',
    }),
  ),
  http.get('*/api/v1/remediation/executions', () =>
    HttpResponse.json({
      items: [mockExecutionQueued],
      total: 1,
      limit: 50,
      offset: 0,
    }),
  ),
  http.post('*/api/v1/remediation/executions', () =>
    HttpResponse.json(mockExecutionQueued, { status: 201 }),
  ),
  http.post('*/api/v1/remediation/executions/:id/run', () =>
    HttpResponse.json(mockExecutionResult),
  ),
  http.post('*/api/v1/remediation/executions/:id/verify-recovery', () =>
    HttpResponse.json(mockRecoveryRecovered),
  ),
  http.get('*/api/v1/remediation/recovery-verifications', () =>
    HttpResponse.json({
      items: [mockRecoveryRecovered],
      total: 1,
      limit: 50,
      offset: 0,
    }),
  ),
  http.get('*/api/v1/remediation/rollbacks', () =>
    HttpResponse.json({
      items: [mockRollback],
      total: 1,
      limit: 50,
      offset: 0,
    }),
  ),
];
