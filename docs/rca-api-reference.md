# Chronyx (AstraQ) — RCA API Reference (Phase 3, M5)

Base URL: `http://localhost:8000/api/v1/rca`

## Endpoints
- `GET /rca/health` — Verifies `investigation_storage`, `rca_engine`, `evidence_correlator`, and `orchestrator`.
- `POST /rca/investigate` — Body: `{"incident_id": "..."}` → `201 Created` with `InvestigateResponse`.
- `GET /rca/investigations` — Query: `incident_id`, `status`, `limit`, `offset` → `PaginatedResponse[InvestigationRecord]`.
- `GET /rca/investigations/{investigation_id}` — Returns `InvestigationRecord` (`404` if not found).
- `GET /rca/investigations/{investigation_id}/evidence` — Returns `EvidenceCollection`.
- `GET /rca/investigations/{investigation_id}/graph` — Returns `RCAGraphResponse` (`nodes`, `edges`, `primary_root_cause`, `affected_services`, `propagation_paths`, `A -> B` means `A` depends on `B`).
- `GET /rca/investigations/{investigation_id}/timeline` — Returns chronological `List[RCATimelineEvent]`.
