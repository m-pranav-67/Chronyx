# Chronyx Phase 4.1, H3-M0 — Authentication & Authorization Architecture Audit and Security Design

**Date:** 2026-12-23  
**Status:** AUDIT & DESIGN ONLY (No implementation)  
**Verified Baselines:** `backend` (`9162cad`), `frontend` (`f2a562e`), `integration` (`8f71387`)

---

## 1. Executive Summary

Chronyx currently has **no backend authentication or authorization**. All FastAPI endpoints—including remediation approval, controlled execution, and rollback status transitions—accept unauthenticated requests and trust client-supplied actor strings (`requested_by`, `decision_by`, `actor`). While the frontend includes `SignInPage` and `SignUpPage` routes, there is no backend identity provider, session/token validation, or server-side RBAC enforcement.

---

## 2. Verified Current Authentication Architecture

Inspected `origin/backend:backend/app/main.py` and `origin/backend:backend/app/api/remediation.py`:
- **Verified existing capabilities:** FastAPI app with `CORSMiddleware` (`allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`), Pydantic v2 request validation, SQLite WAL persistence for telemetry/incidents/remediation.
- **Missing capabilities:** User registration, login/logout endpoints, password hashing, JWT/session tokens, token expiration/revocation, refresh tokens, `get_current_user` dependency, authentication middleware.

---

## 3. Verified Current Authorization Architecture

- **Missing capabilities:** Role or permission models, RBAC dependencies, endpoint-level authorization checks, ownership or separation-of-duty enforcement.

---

## 4. Remediation Approval Security Audit

1. **Can a caller claim to be another user?** Yes — `requested_by`, `decision_by`, and `actor` are free-text strings in JSON bodies.
2. **Can a caller approve their own request?** Yes — no identity comparison between requester and approver.
3. **Can a caller reject or cancel another user's approval?** Yes — any caller can hit `/approvals/{id}/reject` or `/cancel`.
4. **Can a caller trigger an execution without sufficient permissions?** Yes — `/executions` and `/executions/{id}/run` require no auth.
5. **Can an expired or rejected approval authorize execution?** No — `ApprovalService` and `ExecutionService` enforce expiry, rejection, and payload hash integrity server-side, but without actor authentication.
6. **Is the recommendation/action payload revalidated before execution?** Yes — `approved_payload_hash` is checked.
7. **Are audit records tied to authenticated identities?** No — tied only to unverified client-supplied strings.
8. **Can authorization be bypassed by directly calling an API endpoint?** Yes — all endpoints are unauthenticated.

---

## 5. Sensitive Endpoint Inventory

| Endpoint | Current AuthN | Current AuthZ | Identity Source | Weakness | Recommended Protection |
|---|---|---|---|---|---|
| `POST /api/v1/remediation/approvals` | None | None | `payload.requested_by` | Spoofable requester | Require `OPERATOR`/`ADMIN`; derive from principal |
| `POST /api/v1/remediation/approvals/{id}/approve` | None | None | `payload.decision_by` | Spoofable approver; self-approval | Require `APPROVER`/`ADMIN`; enforce separation of duties |
| `POST /api/v1/remediation/approvals/{id}/reject` | None | None | `payload.decision_by` | Spoofable actor | Require `APPROVER`/`ADMIN` |
| `POST /api/v1/remediation/approvals/{id}/cancel` | None | None | `payload.actor` | Any caller can cancel | Require requester, `APPROVER`, or `ADMIN` |
| `POST /api/v1/remediation/executions` | None | None | `payload.requested_by` | Spoofable requester | Require `OPERATOR`/`ADMIN` |
| `POST /api/v1/remediation/executions/{id}/run` | None | None | None | Unauthenticated execution | Require `OPERATOR`/`ADMIN`; re-verify approval |
| `PATCH /api/v1/remediation/rollbacks/{id}/status` | None | None | `payload.actor` | Spoofable actor | Require `OPERATOR`/`APPROVER`/`ADMIN` |

---

## 6. Proposed Authentication Design

**Recommended Architecture:** **Argon2id password hashing + server-side opaque HTTP-only cookie sessions stored in SQLite WAL** (with optional Bearer token support for CLI/API clients).
- **Why:** Lightweight for local Ryzen 5 / 8 GB RAM, zero external infra, immune to `localStorage` XSS token theft, instant server-side revocation on logout.
- **Lifecycle:**
  - `POST /api/v1/auth/login` → verifies Argon2id hash, creates session row in `auth_sessions` (TTL 8h, sliding or absolute), sets `HttpOnly; SameSite=Lax; Path=/` cookie.
  - `POST /api/v1/auth/logout` → deletes/revokes session row and clears cookie.
  - `GET /api/v1/auth/me` → returns authenticated user + role.
- **Secrets:** Session signing/CSRF secret loaded from environment variable (`CHRONYX_SECRET_KEY`), never hardcoded.

---

## 7. Proposed RBAC Permission Matrix

| Capability | ADMIN | OPERATOR | APPROVER | VIEWER |
|---|---|---|---|---|
| Dashboard, Discovery, Telemetry, Incidents, RCA (Read) | Yes | Yes | Yes | Yes |
| Generate Recommendations / Assess Risk | Yes | Yes | No | No |
| Create Approval Request | Yes | Yes | No | No |
| Approve / Reject Approval | Yes | No | Yes | No |
| Create & Run Execution | Yes | Yes | No | No |
| Verify Recovery / Recommend Rollback | Yes | Yes | Yes (Verify) | No |
| User & Role Management | Yes | No | No | No |
| View Audit Records | Yes | Yes | Yes | Yes |

---

## 8. Approval & Execution Security Design

1. Backend derives `requested_by`, `decision_by`, and `actor` exclusively from `current_user.username` (ignoring/removing client-supplied actor fields).
2. **Separation of duties:** An `OPERATOR` who requests an approval cannot approve their own request (`requested_by != current_user.username`), unless explicitly overridden in single-user local dev mode.
3. Execution re-validates approval status, expiry, and `approved_payload_hash` immediately before adapter invocation.

---

## 9. Frontend Security Architecture

- Wire `SignInPage` / `SignUpPage` to `/api/v1/auth/login` and `/api/v1/auth/me` with `credentials: 'include'`.
- Wrap `AppShell` routes in a `RequireAuth` guard; redirect `401` responses to `/signin`.
- Filter `SIDEBAR_NAV_GROUPS` and action buttons by `currentUser.role` (UX convenience only; backend enforces all permissions).

---

## 10. Threat Model

- **Identity Spoofing:** Mitigated by deriving actor from server-side `current_user`.
- **XSS Token Theft:** Mitigated by `HttpOnly` cookies instead of `localStorage`.
- **CSRF:** Mitigated by `SameSite=Lax` cookies + custom `X-Requested-With` / CSRF token on state-changing requests.
- **Brute-Force Login:** Mitigated by per-username/IP rate limiting and temporary lockout.
- **Privilege Escalation / Direct API Bypass:** Mitigated by FastAPI `Depends(require_roles(...))` on every mutating endpoint.

---

## 11. Security Testing Strategy

- Unauthenticated `401` tests on all protected endpoints.
- Role-matrix `403` tests (`VIEWER` cannot mutate, `OPERATOR` cannot approve, `APPROVER` cannot execute).
- Separation-of-duties test (requester cannot self-approve).
- Expired/revoked session tests and audit-log actor integrity assertions.

---

## 12. Implementation Roadmap

- **H3-M1:** SQLite `users` & `auth_sessions` tables, Argon2id hashing, `/auth/login`, `/auth/logout`, `/auth/me`.
- **H3-M2:** RBAC dependencies (`require_roles`) and actor-derivation integration in `remediation.py`.
- **H3-M3:** Frontend `AuthContext`, `RequireAuth` route guard, `SignInPage` integration, and security regression tests.

---

## 13. Known Risks & Unresolved Design Decisions

- **Single-user local dev ergonomics:** Whether `CHRONYX_ALLOW_SELF_APPROVAL=true` should be configurable for solo developers.
- **Sign-up policy:** Whether `/signup` should be disabled in production or default new users to `VIEWER`.

---

## 14. Completeness Review — Exact Backend Code Findings (`origin/backend` @ `9162cad`)

### 14.1 Approval Implementation (`backend/app/remediation/approval_service.py`)
- **`ApprovalService.create_approval(recommendation_id, requested_by, ttl_minutes=60)`**: Stores `requested_by` as an unvalidated string on `ApprovalRequest`.
- **`ApprovalService.approve(approval_id, decision_by, reason)`** and **`reject(approval_id, decision_by, reason)`**: Store `decision_by` as an unvalidated string. `_expire_if_needed(req, ts)` enforces expiry before state transition, and terminal states (`APPROVED`, `REJECTED`, `CANCELLED`, `EXPIRED`) are immutable once decided. **Self-approval is currently possible** because `decision_by != req.requested_by` is not checked.
- **`ApprovalService.cancel(approval_id, actor, reason)`**: Accepts any `actor` string without ownership or role checks.
- **`ApprovalService.check_authorization(recommendation_id)`**: Verifies `APPROVED` status, expiry, and payload hash, but has no authenticated principal check.

### 14.2 Execution & Infrastructure (`execution/service.py`, `core/config.py`)
- **`ExecutionService.run_execution(execution_id)`**: Enforces `ExecutionStatus.QUEUED` and preflight checks, but has no `current_user` or RBAC dependency.
- **`Settings` (`backend/app/core/config.py`)**: Uses `pydantic-settings` (`BaseSettings`) with `telemetry_db_path` and `telemetry_sqlite_wal=True`; `CHRONYX_SECRET_KEY`, `CHRONYX_ALLOW_SELF_APPROVAL=false`, and `CHRONYX_PUBLIC_REGISTRATION=false` can be added cleanly without breaking existing config.

### 14.3 Additional Security Design Controls
- **Immutable User IDs:** Store `user_id` (UUID) alongside `username` in audit records so username renames never break audit attribution.
- **Public Registration & Bootstrap:** Public `/signup` disabled by default (`CHRONYX_PUBLIC_REGISTRATION=false`); first `ADMIN` bootstrapped via CLI or `CHRONYX_BOOTSTRAP_ADMIN_*` env vars.
- **Self-Approval:** Disabled by default (`CHRONYX_ALLOW_SELF_APPROVAL=false`); `decision_by_user_id != requested_by_user_id` enforced in `ApprovalService.approve()`.
- **Rate Limiting & Reset:** Per-IP/username login rate limiting (e.g. 5 attempts / 5 min) and admin-initiated password reset tokens (short-lived, single-use, hashed in SQLite).
- **Audit-Log Integrity Limitation:** SQLite WAL tables are append-only by convention, not cryptographically tamper-evident; root/host compromise can still alter local SQLite files.
