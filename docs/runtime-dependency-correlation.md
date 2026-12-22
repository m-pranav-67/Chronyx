# Chronyx (AstraQ) — Runtime Dependency Correlation (Phase 2, M3)

## Correlation Rules
- Direction convention: **`A -> B` means service `A` depends on service `B`**.
- `OBSERVED`: Established when a span from `A` includes explicit destination attributes (`peer.service` or `rpc.service`) matching a known inventory service `B`.
- `DECLARED_ONLY`: Declared in `InventoryStore` without observed runtime span evidence.
- `UNVERIFIED`: Span includes destination attributes (e.g. `server.address`) not matched to a known inventory service.
- Two services merely sharing a `trace_id` or `parent_span_id` without destination attributes do **not** create a cross-service dependency.

## Endpoints
- `GET /api/v1/telemetry/dependencies`
- `GET /api/v1/telemetry/dependencies/{service_id}`
