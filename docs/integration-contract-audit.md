# Chronyx (AstraQ) — Phase 2 Integration Contract Audit

- **Backend Base URL**: `http://localhost:8000/api/v1`
- **Frontend Origin (CORS)**: `http://localhost:5173` (configured via `CORS_ORIGINS`)
- **API Client**: [src/services/apiClient.ts](file:///home/pranav/Project/Chronyx/src/services/apiClient.ts)

## Endpoint Mapping
- `GET /health` -> `chronyxApi.getHealth()`
- `GET /discovery/services` -> `chronyxApi.getServices()`
- `POST /discovery/parse` -> `chronyxApi.parseConfig()` / `parseConfigFile()`
- `GET /graph` -> `chronyxApi.getGraph()`
- `GET /graph/{service_id}` -> `chronyxApi.getServiceGraphDetails()`
- `GET /telemetry/health` & `POST /telemetry/health/evaluate` -> `getRuntimeHealth()`, `evaluateRuntimeHealth()`
- `GET /telemetry/dependencies` -> `getRuntimeDependencies()`
- `GET /telemetry/metrics` & `/telemetry/metrics/aggregate` -> `getMetrics()`, `getMetricAggregation()`
- `GET /telemetry/traces`, `/traces/{trace_id}`, `/traces/{trace_id}/logs` -> `getTraces()`, `getTraceDetail()`, `getTraceLogs()`
- `GET /telemetry/logs` -> `getLogs()`
- `GET /telemetry/services/{service_id}/summary` -> `getServiceSummary()`

## Known Limitations
- `AnalyticsPage`, `TracesPage`, and `EvidencePage` still contain Phase 1 UI shells; `apiClient.ts` now provides typed methods for all Phase 2 telemetry endpoints so they can be wired incrementally without backend changes.
