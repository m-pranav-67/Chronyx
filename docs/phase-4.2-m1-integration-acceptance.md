# Chronyx Phase 4.2, M1 — Integration & Acceptance Report

**Date:** 2026-12-24  
**Branch:** `integration`  
**Backend Source:** `origin/backend` (`7086118`) → merged at `4c54785`  
**Frontend Source:** `origin/frontend` (`954b62a`) → merged at `0b3d00f` (see `git log`)

## 1. Integrated Changes

- **Backend:** API-wide RBAC (`TELEMETRY_INGEST`, `INCIDENTS_MANAGE`, `RCA_INVESTIGATE`, resource-specific remediation `GET` permissions), `.gitignore` hygiene cleanup.
- **Frontend:** `NullForce3DLogo` WebGL pre-check (`isWebGLAvailable()`), `WebGLErrorBoundary`, `NullForceFallback` SVG/CSS fallback, and `public/favicon.svg`.

## 2. Verification Results

- **Backend pytest (`cd backend && .venv/bin/pytest -q`):** **65 passed, 0 failed** (`10.39s`).
- **Frontend Vitest (`npm run test`):** **8 test files passed, 20 tests passed** (`7.87s`).
- **Frontend Build (`npm run build`):** **Exited 0** (`✓ 3967 modules transformed`, `✓ built in 1.50s`).
- **Playwright E2E (`npm run test:e2e`):** **2 passed** (`11.9s`, headless Google Chrome `159.0.8154.112`).

## 3. Docker & Runtime Notes

- `chronyx-backend` rebuilt cleanly (`docker compose up -d --build backend`), `GET /api/v1/health` → `200`.
- `GET /api/v1/auth/me` inside Docker returned `500` due to SQLite file permissions on `/app/data/chronyx_telemetry.db` for the non-root `chronyx` container user (`sqlite3.OperationalError: unable to open database file`). Running `uvicorn` locally with `.venv/bin/uvicorn` has full write access to `backend/data/chronyx_telemetry.db`.
