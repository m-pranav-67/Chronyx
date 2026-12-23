# Chronyx Phase 4.2, M1 — API-Wide Authorization Hardening

**Date:** 2026-12-23  
**Branch:** `backend`

## API Permission Matrix

| Router | Endpoint(s) | Required Permission |
|---|---|---|
| `router.py` | `GET /api/v1/health` | Public (health check) |
| `discovery.py` | `/api/v1/discovery/*` | `Permission.SERVICES_READ` |
| `graph.py` | `/api/v1/graph*` | `Permission.SERVICES_READ` |
| `telemetry.py` | `/api/v1/telemetry/*` | `Permission.TELEMETRY_READ` (see ingestion policy below) |
| `incidents.py` | `/api/v1/incidents*` | `Permission.INCIDENTS_READ` |
| `rca.py` | `/api/v1/rca/*` | `Permission.RCA_READ` |
| `remediation.py` | `GET /api/v1/remediation/*` | `Permission.APPROVALS_READ` |
| `remediation.py` | `POST /approvals`, `/approve`, `/reject`, `/cancel` | `APPROVALS_CREATE` / `APPROVALS_DECIDE` |
| `remediation.py` | `POST /executions`, `/run`, `/cancel` | `EXECUTIONS_EXECUTE` |
| `remediation.py` | `POST /rollback-recommendations`, `PATCH /rollbacks/{id}/status` | `ROLLBACKS_MANAGE` |
| `users.py` | `/api/v1/users*` | `USERS_READ` / `USERS_MANAGE` / `AUDIT_READ` |

## Telemetry Ingestion Decision

Telemetry ingestion (`/telemetry/metrics`, `/traces`, `/logs`) now requires an authenticated session (`Permission.TELEMETRY_READ` at router level), preventing anonymous ingestion. Dedicated machine-to-machine API key authentication for external agents is deferred until external agent deployment.

## Test Results

- `cd backend && .venv/bin/pytest -v`: **58 passed, 0 failed** (`3.78s`).
