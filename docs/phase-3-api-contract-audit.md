# Chronyx (AstraQ) — Phase 3 API Contract Audit

All Phase 3 `/api/v1/incidents/*` and `/api/v1/rca/*` endpoints in `backend/app/api/incidents.py` and `backend/app/api/rca.py` match `src/services/apiClient.ts` (`Incident`, `InvestigationRecord`, `EvidenceCollection`, `RCAGraphResponse`, `RCATimelineEvent`, `PaginatedResponse`) with zero schema mismatches.
