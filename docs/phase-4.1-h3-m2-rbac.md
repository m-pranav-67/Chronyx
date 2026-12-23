# Chronyx Phase 4.1, H3-M2 — Backend Role-Based Access Control (RBAC)

**Date:** 2026-12-23  
**Branch:** `backend`

## Roles & Permissions

- **`backend/app/auth/rbac.py`**: Defines `Role` (`ADMIN`, `OPERATOR`, `APPROVER`, `VIEWER`), granular `Permission` enums (`users.read`, `users.manage`, `services.*`, `telemetry.*`, `incidents.*`, `rca.*`, `remediation.*`, `approvals.*`, `executions.*`, `recovery.read`, `rollbacks.manage`, `audit.read`), and `ROLE_PERMISSIONS`.

## Role Persistence & Migration

- `AuthStorage._init_schema()` safely adds `role TEXT NOT NULL DEFAULT 'VIEWER'` to existing `auth_users` tables and backfills `is_admin = 1` rows to `ADMIN`.
- `auth_audit_events` records `actor_user_id`, `target_user_id`, `operation`, `previous_value`, `new_value`, and `timestamp`.

## Authorization Dependencies & CSRF

- **`backend/app/api/auth.py`**: `require_permissions(*required)` and `require_roles(*allowed)` enforce `401` for unauthenticated requests and `403` for insufficient permissions.
- **CSRF:** Double-submit cookie (`chronyx_csrf` + `X-CSRF-Token` header) enforced on cookie-authenticated `POST`/`PUT`/`PATCH`/`DELETE` requests.

## User Administration API

- `GET /api/v1/users`, `GET /api/v1/users/{user_id}`, `POST /api/v1/users`, `PATCH /api/v1/users/{user_id}`, `PATCH /api/v1/users/{user_id}/role`, `PATCH /api/v1/users/{user_id}/status`, `GET /api/v1/users/audit/events`.
- Prevents self-role elevation and disabling/removing the last active administrator.

## Test Results

- `cd backend && .venv/bin/pytest -v`: **54 passed, 0 failed** (`3.53s`).
