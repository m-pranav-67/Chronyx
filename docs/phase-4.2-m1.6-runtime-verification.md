# Chronyx Phase 4.2, M1.6 — Docker Persistence & Authentication Lifecycle Verification

**Date:** 2026-12-24  
**Branch:** `integration` (`ed15047`)

## 1. Container & SQLite Persistence

- **Runtime User:** `uid=1000(chronyx) gid=1000(chronyx)` (non-root)
- **Data Volume:** `chronyx_chronyx_data` mounted at `/app/data` (`drwxr-xr-x chronyx:chronyx`)
- **SQLite Mode:** `PRAGMA journal_mode` = `wal`
- **Tables Present:** `auth_users`, `auth_sessions`, `auth_audit_events`

## 2. Live Docker Authentication Lifecycle

- `GET /api/v1/health` → `200`
- `GET /api/v1/auth/me` (unauthenticated) → `401`
- `POST /api/v1/auth/login` (valid credentials) → `200`
- `GET /api/v1/auth/me` (with session cookie) → `200`
- `GET /api/v1/discovery/services` (with session cookie) → `200`
- `POST /api/v1/auth/logout` (with session + `X-CSRF-Token`) → `204`
- `GET /api/v1/auth/me` (after logout) → `401`
- `GET /api/v1/discovery/services` (after logout) → `401`

## 3. Regression Results

- **Backend pytest (`cd backend && .venv/bin/pytest -q`):** **65 passed, 0 failed** (`9.32s`)
- **Frontend Vitest (`npm run test`):** **8 test files passed, 20 tests passed** (`6.23s`)
- **Frontend Build (`npm run build`):** **Exited 0** (`✓ built in 1.58s`)
