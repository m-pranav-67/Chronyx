# Chronyx (AstraQ) — Telemetry Schema & Storage (Phase 2, M1)

## Data Models (`backend/app/telemetry/models.py`)

All timestamps must be timezone-aware and are normalized to **UTC**.

- **`MetricSample`**: `id`, `service_id`, `metric_name`, `metric_value` (finite float), `unit`, `timestamp`, `source`, `resource_attributes`, `metric_attributes`.
- **`SpanRecord`**: `trace_id`, `span_id`, `parent_span_id`, `service_id`, `operation_name`, `start_time`, `end_time` (`>= start_time`), `duration_ms` (`>= 0`), `status` (`UNSET | OK | ERROR`), `span_kind`, `attributes`.
- **`TraceRecord`**: `trace_id`, `root_service_id`, `start_time`, `end_time`, `duration_ms`, `status`, `span_count`.
- **`LogRecord`**: `id`, `service_id`, `timestamp`, `severity` (`DEBUG | INFO | WARNING | ERROR | CRITICAL`), `message`, `trace_id`, `span_id`, `attributes`.
- **`RuntimeServiceStatus`**: `service_id`, `status` (`UNKNOWN | HEALTHY | DEGRADED | UNAVAILABLE`, defaults to `UNKNOWN`), `last_observed_at`, `last_telemetry_at`, `observation_source`, `evidence_summary`.

## SQLite Storage (`backend/app/telemetry/storage.py`)

- **WAL Mode**: Enabled by default (`PRAGMA journal_mode=WAL;`) for concurrent reads/writes.
- **Tables**:
  - `metric_samples` (indexed on `(service_id, timestamp)`)
  - `traces` (indexed on `start_time`)
  - `spans` (composite PK `(trace_id, span_id)`, indexed on `(service_id, start_time)` and `trace_id`)
  - `logs` (indexed on `(service_id, timestamp)` and `trace_id`)
  - `runtime_service_observations` (PK `service_id`)
- **Retention**: `delete_expired_records()` prunes rows older than `TELEMETRY_RETENTION_HOURS` (default `24`).
- **Configuration** (`backend/.env.example`): `TELEMETRY_DB_PATH`, `TELEMETRY_SQLITE_WAL`, `TELEMETRY_MAX_RECORDS`, `TELEMETRY_RETENTION_HOURS`, `TELEMETRY_QUERY_LIMIT`, `TELEMETRY_MAX_BATCH_SIZE`, `TELEMETRY_MAX_ATTRIBUTES`, `TELEMETRY_MAX_MESSAGE_LENGTH`, `TELEMETRY_MAX_OPERATION_LENGTH`.
