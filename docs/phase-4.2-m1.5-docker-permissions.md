# Chronyx Phase 4.2, M1.5 — Docker SQLite Permissions & Auth Runtime Repair

**Date:** 2026-12-24  
**Branch:** `integration`

## Root Cause

`docker-compose.yml` previously bind-mounted `./data:/app/data`, which Docker created on the host as `root:root` when absent. Inside `chronyx-backend`, the non-root `chronyx` user could not open or create SQLite WAL/SHM files in `/app/data`, causing `GET /api/v1/auth/me` to return `500` (`sqlite3.OperationalError: unable to open database file`).

## Solution

- **`backend/Dockerfile`:** Added `mkdir -p /app/data` before `chown -R chronyx:chronyx /app` while keeping `USER chronyx` (non-root).
- **`docker-compose.yml`:** Switched `/app/data` to a named Docker volume (`chronyx_data:/app/data`) so Docker initializes it with `chronyx:chronyx` ownership and preserves SQLite WAL data across container restarts and rebuilds.

## Verification

- `GET http://localhost:8000/api/v1/health` → **`200`**
- `GET http://localhost:8000/api/v1/auth/me` (unauthenticated) → **`401`**
- `GET http://localhost:8000/api/v1/discovery/services` (unauthenticated) → **`401`**
