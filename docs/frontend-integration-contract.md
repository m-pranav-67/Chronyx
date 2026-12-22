# Chronyx (AstraQ) — Frontend Integration Contract (Phase 2)

- **Backend Base URL**: `http://localhost:8000/api/v1`
- **Allowed Frontend Origin (CORS)**: `http://localhost:5173` (configured via `CORS_ORIGINS` in `backend/.env`)
- **Timestamps**: UTC ISO-8601.
- **Pagination**: `{ "items": [...], "limit": int, "offset": int, "returned_count": int, "has_more": bool }`.

## Endpoints

### Discovery & Structural Graph (Phase 1)
- `GET /health`
- `GET /discovery/services`
- `POST /discovery/parse`
- `GET /graph`
- `GET /graph/{service_id}`

### Telemetry Ingestion (Phase 2, M2)
- `POST /telemetry/metrics`
- `POST /telemetry/traces`
- `POST /telemetry/logs`

### Runtime Health & Dependencies (Phase 2, M3)
- `GET /telemetry/health` & `GET /telemetry/health/{service_id}`
- `POST /telemetry/health/evaluate`
- `GET /telemetry/dependencies` & `GET /telemetry/dependencies/{service_id}` (`OBSERVED` | `DECLARED_ONLY` | `UNVERIFIED`, `A -> B` means `A` depends on `B`)

### Unified Telemetry Queries (Phase 2, M4)
- `GET /telemetry/metrics` (`service_id`, `metric_name`, `start_time`, `end_time`, `sort_order`, `limit`, `offset`)
- `GET /telemetry/metrics/aggregate` (`service_id`, `metric_name`, `aggregation`: `latest|min|max|avg|count|sum|rate`, `interval`, `start_time`, `end_time`)
- `GET /telemetry/traces` (`service_id`, `trace_id`, `start_time`, `end_time`, `status`, `limit`, `offset`)
- `GET /telemetry/traces/{trace_id}` (`trace`, `spans`, `failed_span_count`)
- `GET /telemetry/traces/{trace_id}/logs` (`span_id`, `limit`, `offset`)
- `GET /telemetry/logs` (`service_id`, `severity`, `trace_id`, `span_id`, `start_time`, `end_time`, `search`, `sort_order`, `limit`, `offset`)
- `GET /telemetry/services/{service_id}/summary`
