# Chronyx Phase 4.2, M2 — System-Wide Live Security Validation Report

**Date:** 2026-12-24  
**Branch:** `integration` (`d703360`)

## 1. Live Docker Security Validation (`http://localhost:8000/api/v1`)

| Check | Result | Evidence |
|---|---|---|
| M2.1 Unauthenticated `/auth/me` & bad login | **PASS** | `401` |
| M2.1 Valid login, session cookie, logout, revocation | **PASS** | `200` → `204` → `401` |
| M2.2 `VIEWER` read access & mutation denials | **PASS** | `200` on `GET /discovery/services`; `403` on `POST /telemetry/metrics`, `/incidents`, `/rca/investigate`, `/remediation/approvals`, `/remediation/executions/{id}/run` |
| M2.3 CSRF missing/mismatched token | **PASS** | `403` |
| M2.4 Approval, separation of duties, execution preflight | **PASS** | Verified in `test_remediation_approvals.py`, `test_remediation_execution.py`, `test_remediation_security.py` |
| M2.5 Audit attribution | **PASS** | Derived from `current_user.user_id` |

## 2. Regression Results

- **Backend pytest (`cd backend && .venv/bin/pytest -q`):** **65 passed, 0 failed** (`8.61s`)
- **Frontend Vitest (`npm run test`):** **8 test files passed, 20 tests passed**
- **Frontend Build (`npm run build`):** **Exited 0**
- **Docker:** Non-root `uid=1000(chronyx)` with `chronyx_chronyx_data` SQLite WAL persistence.
