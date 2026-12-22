# Chronyx (AstraQ) — Recovery Verification & Rollback Tracking (Phase 4, M5)

## Recovery Decision Policy (`backend/app/remediation/recovery/engine.py`)
- **`SIMULATION` executions**: Always `INCONCLUSIVE` (simulation never proves real recovery).
- **`CONTROLLED` executions**:
  - `HEALTHY` telemetry → `RECOVERED`
  - `UNAVAILABLE` telemetry → `NOT_RECOVERED`
  - `DEGRADED` telemetry → `PARTIALLY_RECOVERED`
  - `UNKNOWN` / missing / stale telemetry → `INCONCLUSIVE`

## Rollback Tracking
- Rollback recommendations require explicit `approval_id` before transitioning to `APPROVED`.
- Audit events are append-only in `remediation_rollback_audit`.
