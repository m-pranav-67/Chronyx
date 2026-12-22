# Chronyx (AstraQ) — Runtime Health Evaluation (Phase 2, M3)

## Health States
- **`UNKNOWN`**: No telemetry in the evaluation window, telemetry older than `HEALTH_TELEMETRY_MAX_AGE_SECONDS` (default `300s`), evaluation disabled, or service not in inventory.
- **`HEALTHY`**: Fresh telemetry exists and no degradation or unavailability rule is violated.
- **`DEGRADED`**: Fresh telemetry exceeds any configured threshold (`HEALTH_CPU_DEGRADED_PERCENT=85.0`, `HEALTH_MEMORY_DEGRADED_PERCENT=85.0`, `HEALTH_LATENCY_DEGRADED_MS=1000.0`, `HEALTH_ERROR_RATE_DEGRADED_PERCENT=5.0` when both `http.error.count` and `http.request.count > 0` exist).
- **`UNAVAILABLE`**: Explicit availability signal (`service.availability` or `availability` <= `0.0`) observed within the freshness window.

## Precedence
`UNAVAILABLE` > `DEGRADED` > `UNKNOWN` > `HEALTHY`. All evaluated evidence items are preserved in `RuntimeHealthEvaluation.evidence`.

## Endpoints
- `GET /api/v1/telemetry/health`
- `GET /api/v1/telemetry/health/{service_id}`
- `POST /api/v1/telemetry/health/evaluate`
