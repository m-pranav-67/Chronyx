# Chronyx (AstraQ) — Phase 2.5 Frontend Observability Completion

## Completed Pages (on `frontend`)
- **`AnalyticsPage`** (`src/pages/Analytics/AnalyticsPage.tsx`): Connects to `GET /api/v1/telemetry/metrics` and `GET /api/v1/telemetry/metrics/aggregate` with service/metric/aggregation/interval filters and Recharts time-series visualization.
- **`TracesPage`** (`src/pages/Traces/TracesPage.tsx`): Connects to `GET /api/v1/telemetry/traces`, `GET /api/v1/telemetry/traces/{trace_id}`, and `GET /api/v1/telemetry/traces/{trace_id}/logs` to display trace lists, span hierarchies, and correlated logs.
- **`EvidencePage`** (`src/pages/Evidence/EvidencePage.tsx`): Connects to `GET /api/v1/telemetry/health`, `POST /api/v1/telemetry/health/evaluate`, and `GET /api/v1/telemetry/dependencies` to display runtime health (`UNKNOWN`, `HEALTHY`, `DEGRADED`, `UNAVAILABLE`), supporting evidence, and `OBSERVED` / `DECLARED_ONLY` / `UNVERIFIED` dependencies (`A -> B`).

## Known Limitations
- No frontend unit test runner (e.g. Vitest) is configured in `package.json`; verification uses `tsc -b && vite build`.
