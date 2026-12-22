# Chronyx (AstraQ) — Controlled Remediation Execution Framework (Phase 4, M4)

## Lifecycle
`Recommendation → Risk Assessment → Human Approval → Authorization → Execution Request → Preflight Validation → Controlled Execution → Execution Result`

## Adapters
- **`SimulationAdapter`** (`simulation-adapter`, default): Validates and simulates allowlisted actions without modifying external infrastructure.
- **`ControlledAdapter`** (`controlled-adapter`): Disabled by default (`enabled=False`); fails closed in preflight unless explicitly enabled.

## Endpoints
- `POST /api/v1/remediation/executions`
- `GET /api/v1/remediation/executions`
- `GET /api/v1/remediation/executions/{execution_id}`
- `POST /api/v1/remediation/executions/{execution_id}/run`
- `POST /api/v1/remediation/executions/{execution_id}/cancel`
- `GET /api/v1/remediation/executions/{execution_id}/audit`
- `GET /api/v1/remediation/recommendations/{recommendation_id}/executions`
