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

---

## 3. M2.8 Security Validation Closure

- **4-Role Live Docker RBAC (`http://localhost:8000/api/v1`):** **PASS**
  - `ADMIN` (`m16_tester`): creates `OPERATOR` and `APPROVER` users (`201`).
  - `OPERATOR` (`m2_op`): `POST /telemetry/metrics` (`200`), denied `POST /remediation/approvals/{id}/approve` (`403`) and `GET /users` (`403`).
  - `APPROVER` (`m2_app`): denied `POST /remediation/executions/{id}/run` (`403`) and `POST /telemetry/metrics` (`403`).
  - `VIEWER` (`m2_viewer`): `GET /discovery/services` (`200`), denied all mutations (`403`).
- **Live Browser E2E (`e2e/live-auth.spec.ts`):**
  - Anonymous `/dashboard` → `/signin` redirect: **PASS**.
  - Live browser login via `SignInPage`: **NOT VERIFIED / BLOCKED** (form submission remained on `/signin`, likely due to `type="email"` HTML5 validation on non-email usernames; mocked `navigation.spec.ts` and `remediation-lifecycle.spec.ts` **PASS**).
