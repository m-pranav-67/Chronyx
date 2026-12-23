# Chronyx Phase 4.1, H3-M5 — Security Testing and Hardening Report

**Date:** 2026-12-23  
**Backend Baseline:** `7c4d1d2` (`backend`)  
**Frontend Baseline:** `2b1a560` (`frontend`)

## 1. Security Test Coverage Summary

| Layer | Suite | Result | Classification |
|---|---|---|---|
| Backend | `cd backend && .venv/bin/pytest -v` | **57 passed, 0 failed** (`5.14s`) | Unit + FastAPI `TestClient` integration |
| Frontend | `npm run test` (Vitest) | **8 files, 20 tests passed** (`4.53s`) | Unit/API-client + RTL component (MSW) |
| Frontend | `npm run build` | **Exited 0** (`1.16s`) | TypeScript + Vite production bundle |
| Frontend | `npm run test:e2e` (Playwright) | **2 passed** (`12.6s`) | Browser UI navigation & rendering |

## 2. Security Findings & Hardening

- **Authentication (Informational — Verified):** Argon2id hashing (`argon2-cffi`), opaque `secrets.token_urlsafe(32)` sessions stored as SHA-256 `token_hash`, `HttpOnly` cookie, sliding-window login throttling (`429`), and single-admin bootstrap protection (`test_auth.py`).
- **RBAC & CSRF (Informational — Verified):** `ADMIN`, `OPERATOR`, `APPROVER`, `VIEWER` roles with granular `Permission` checks (`401`/`403`), self-role-elevation prevention, last-admin protection, and double-submit `chronyx_csrf` + `X-CSRF-Token` validation (`test_rbac.py`).
- **Approval, Execution & Rollback Authorization (Critical/High — Resolved in M3):** All remediation mutation endpoints derive actor identity from `current_user.user_id`, enforce `APPROVALS_CREATE`, `APPROVALS_DECIDE`, `EXECUTIONS_EXECUTE`, `ROLLBACKS_MANAGE`, and block self-approval (`test_remediation_approvals.py`, `test_remediation_security.py`).
- **Frontend API Clients (Medium — Resolved in M4):** `authApi.ts`, `remediationApi.ts`, and `apiClient.ts` all send `credentials: 'include'` and `X-CSRF-Token` on unsafe methods (`authApi.test.ts`, `RequireAuth.test.tsx`).

## 3. Remaining Risks & Limitations

- **SQLite Audit-Log Tamper Resistance (Low):** Local SQLite WAL tables are append-only by convention, not cryptographically signed.
- **Full-Stack Live Browser-to-Backend E2E:** Deferred to `integration` (H3-M6) where both `backend` and `frontend` reside together.
