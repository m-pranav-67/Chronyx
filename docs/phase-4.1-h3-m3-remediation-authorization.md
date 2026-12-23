# Chronyx Phase 4.1, H3-M3 — Secure Remediation Approval & Execution Authorization

**Date:** 2026-12-23  
**Branch:** `backend`

## Security Architecture

- **Authenticated Identity Derivation (`backend/app/api/remediation.py`):**
  - `POST /api/v1/remediation/approvals` requires `Permission.APPROVALS_CREATE` and derives `requested_by = current_user.user_id` (ignoring client-supplied `requested_by`).
  - `POST /api/v1/remediation/approvals/{id}/approve` and `/reject` require `Permission.APPROVALS_DECIDE` and derive `decision_by = current_user.user_id`.
  - `POST /api/v1/remediation/approvals/{id}/cancel` requires `Permission.APPROVALS_DECIDE` and derives `actor = current_user.user_id`.
- **Separation of Duties (`backend/app/remediation/approval_service.py`):**
  - `ApprovalService.approve()` rejects self-approval (`decision_by.strip() == req.requested_by` raises `ApprovalConflictError` → `409 Conflict`).
- **Snapshot & Execution Integrity:**
  - `ApprovalService.approve()` and `ExecutionService` verify `compute_payload_hash(rec, risk)` against `req.payload_hash`, enforce expiry (`_expire_if_needed`), and reject terminal states.

## Test Results

- `cd backend && .venv/bin/pytest -v`: **56 passed, 0 failed** (`4.20s`), including `tests/test_remediation_security.py`.
