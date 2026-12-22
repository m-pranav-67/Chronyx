# Chronyx (AstraQ) — Agentic Investigation Orchestrator (Phase 3, M4)

## Sequential Workflow
`Incident → Triage → Telemetry Analysis → Trace Analysis → Log Analysis → Dependency Analysis → RCA Synthesis`

- **Statuses**: `PENDING`, `RUNNING`, `PARTIALLY_COMPLETED`, `COMPLETED`, `FAILED`
- **Stage statuses**: `PENDING`, `RUNNING`, `COMPLETED`, `SKIPPED`, `FAILED`
- **Persistence**: `InvestigationStorage` (`rca_investigations` table in SQLite WAL).
- **Failure handling**: Non-synthesis stage failures are recorded and marked `PARTIALLY_COMPLETED`; synthesis or correlation failures mark the investigation `FAILED`.
