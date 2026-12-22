# Chronyx (AstraQ) — Telemetry Ingestion Engine (Phase 2, M2)

## Protocol Selection

Chronyx M2 implements **Chronyx-specific JSON ingestion** (Approach B) over HTTP:
- `POST /api/v1/telemetry/metrics`
- `POST /api/v1/telemetry/traces`
- `POST /api/v1/telemetry/logs`

> **Note**: These endpoints accept Chronyx JSON payloads, **not** standard OTLP/HTTP protobuf or OTLP JSON. Protocol parsing is separated from `TelemetryIngestor` so an OTLP adapter can be added in a future milestone.

## Service Identity & Validation Rules

- `service_id` is resolved against `InventoryStore`. Unknown or missing `service_id` values are rejected with `unknown_service` / `validation_error`. If the inventory is empty, records are rejected with `inventory_unavailable`.
- Timestamps must be timezone-aware and are normalized to **UTC**.
- Percentage metrics (`unit: "%"` or `"percent"`) must be within `0.0`–`100.0`. Non-finite values (`NaN`, `Inf`) are rejected.
- Spans allow out-of-order arrival (`parent_span_id` need not exist yet), validate `end_time >= start_time`, and check `duration_ms` consistency.

## Duplicate & Batch Policy

- Duplicate `id` (metrics/logs) or `(trace_id, span_id)` (spans) are counted in `duplicate_count` without re-inserting.
- Partial acceptance returns `207 Multi-Status` (`partially_accepted`); full acceptance returns `200 OK`; full rejection returns `422`; storage failures return `500`.
- Limits (`backend/.env.example`): `TELEMETRY_MAX_BATCH_SIZE=500`, `TELEMETRY_MAX_ATTRIBUTES=32`, `TELEMETRY_MAX_MESSAGE_LENGTH=4096`, `TELEMETRY_MAX_OPERATION_LENGTH=256`.
