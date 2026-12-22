# Chronyx (AstraQ) — Incident Detection & Management (Phase 3, M1)

## Incident Schema (`backend/app/incidents/models.py`)
- **Severities**: `CRITICAL`, `HIGH`, `MEDIUM`, `LOW`
- **Statuses**: `OPEN`, `INVESTIGATING`, `ROOT_CAUSE_IDENTIFIED`, `RESOLVED`, `FALSE_POSITIVE`
- **Timestamps**: All timestamps (`started_at`, `detected_at`, `updated_at`, `resolved_at`) are UTC-aware.

## Detection & Deduplication (`backend/app/incidents/detector.py`)
- Uses `RuntimeHealthEvaluator.evaluate_all()`.
- `UNKNOWN` and `HEALTHY` services **never** generate incidents.
- `UNAVAILABLE` → `CRITICAL`; `DEGRADED` → `HIGH`.
- **Deduplication**: If an active (`OPEN`, `INVESTIGATING`, `ROOT_CAUSE_IDENTIFIED`) incident already exists for a service, `detect()` updates `updated_at` and merges `evidence_refs` instead of creating a duplicate.

## API Endpoints (`backend/app/api/incidents.py`)
- `POST /api/v1/incidents`
- `GET /api/v1/incidents`
- `GET /api/v1/incidents/{incident_id}`
- `PATCH /api/v1/incidents/{incident_id}`
- `POST /api/v1/incidents/detect`
- `GET /api/v1/incidents/{incident_id}/timeline`
