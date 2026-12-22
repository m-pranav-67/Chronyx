# Chronyx (AstraQ) — Remediation Recommendation Engine (Phase 4, M1)

## Action Categories
- `SERVICE_RESTART`, `SERVICE_SCALE`, `DEPENDENCY_INVESTIGATION`, `CONFIGURATION_RESTORE`, `RESOURCE_RECOVERY`, `MANUAL_INVESTIGATION`

## Rules & Deduplication
- Recommendations are strictly analytical (no execution in M1).
- Inconclusive RCA results produce `MANUAL_INVESTIGATION`.
- Deduplicates active `PROPOSED` recommendations by `(incident_id, target_service_id, action_category)`.

## Endpoints
- `POST /api/v1/remediation/recommendations/generate`
- `GET /api/v1/remediation/recommendations`
- `GET /api/v1/remediation/recommendations/{recommendation_id}`
