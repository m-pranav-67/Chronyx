# Chronyx (AstraQ) — Remediation Risk & Impact Assessment (Phase 4, M2)

## Scoring Dimensions (`backend/app/remediation/risk_engine.py`)
- `action_complexity_and_downtime`: `5.0` (`MANUAL_INVESTIGATION`) to `50.0` (`CONFIGURATION_RESTORE`)
- `dependency_blast_radius`: `min(25.0, len(transitive_dependents) * 8.0)` (`A -> B` means `A` depends on `B`)
- `reversibility_risk`: `5.0` (`REVERSIBLE`) to `30.0` (`IRREVERSIBLE`)
- `confidence_uncertainty`: `0.0` (`HIGH`) to `15.0` (`INCONCLUSIVE`)

Risk levels: `LOW` (<25), `MODERATE` (25–49.9), `HIGH` (50–74.9), `CRITICAL` (>=75).

## Endpoints
- `POST /api/v1/remediation/recommendations/{recommendation_id}/assess-risk`
- `GET /api/v1/remediation/recommendations/{recommendation_id}/risk`
- `GET /api/v1/remediation/risk-assessments`
