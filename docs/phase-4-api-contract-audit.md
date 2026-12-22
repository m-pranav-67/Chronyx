# Phase 4 — Backend–Frontend API Contract Audit

**Date:** 2026-12-22  
**Branch:** `integration`  
**Backend:** `backend/app/api/remediation.py`  
**Frontend:** `src/services/remediationApi.ts`

## Summary

All remediation endpoints consumed by `src/services/remediationApi.ts` were audited against `backend/app/api/remediation.py`. All paths, HTTP methods, request bodies, response schemas, enum values, pagination wrappers (`PaginatedResponse[T]`), and UTC timestamp formats are **Compatible**.

## Endpoint Audit

| Domain | Method & Path | Frontend Method | Status |
|---|---|---|---|
| Recommendations | `GET /api/v1/remediation/recommendations` | `listRecommendations` | Compatible |
| Recommendations | `GET /api/v1/remediation/recommendations/{id}` | `getRecommendation` | Compatible |
| Risk | `POST /api/v1/remediation/recommendations/{id}/assess-risk` | `assessRisk` | Compatible |
| Risk | `GET /api/v1/remediation/recommendations/{id}/risk` | `getRiskAssessment` | Compatible |
| Approvals | `GET /api/v1/remediation/approvals` | `listApprovals` | Compatible |
| Approvals | `POST /api/v1/remediation/approvals` | `createApproval` | Compatible |
| Approvals | `POST /api/v1/remediation/approvals/{id}/approve` | `approveRequest` | Compatible |
| Approvals | `POST /api/v1/remediation/approvals/{id}/reject` | `rejectRequest` | Compatible |
| Executions | `GET /api/v1/remediation/executions` | `listExecutions` | Compatible |
| Executions | `POST /api/v1/remediation/executions` | `createExecution` | Compatible |
| Executions | `POST /api/v1/remediation/executions/{id}/run` | `runExecution` | Compatible |
| Recovery | `POST /api/v1/remediation/executions/{id}/verify-recovery` | `verifyRecovery` | Compatible |
| Recovery | `GET /api/v1/remediation/recovery-verifications` | `listRecoveryVerifications` | Compatible |
| Rollbacks | `GET /api/v1/remediation/rollbacks` | `listRollbacks` | Compatible |

## Notes

- No unresolved mismatches were found.
- Pagination uses `{ items, total, limit, offset }` consistently.
- Timestamps use ISO-8601 UTC format.
