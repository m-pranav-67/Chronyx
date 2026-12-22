# Chronyx (AstraQ) — Evidence Correlation Engine (Phase 3, M2)

## Architecture (`backend/app/rca/evidence_correlator.py`)
`EvidenceCorrelator.correlate()` gathers bounded, deduplicated evidence for an `Incident` across:
- **Incident timeline** (`INCIDENT_EVENT`)
- **Metrics** (`METRIC`)
- **Structured logs** (`LOG`)
- **Distributed traces & spans** (`TRACE`, `SPAN`)
- **Runtime health evaluations** (`HEALTH`)
- **Declared & observed dependencies** (`DECLARED_DEPENDENCY`, `OBSERVED_DEPENDENCY`)

## Correlation & Deduplication
- **Service scope**: Starts from `incident.affected_services` and expands to direct graph neighbors (`get_direct_dependencies`, `get_dependent_services`).
- **Temporal window**: `[incident.started_at - window_before_seconds, incident.detected_at + window_after_seconds]` (default `300s` each side).
- **Deduplication**: Keyed by `(evidence_type, source_record_id)` so duplicate records are never double-counted.
- **Missing data**: Explicitly reported in `EvidenceCollection.missing_data_indicators`.
