# Chronyx (AstraQ) — Phase 3 Architecture Audit

> **Baseline**: `integration` (`9ff55d5`), `backend` (`732a04e`), `frontend` (`2d21077`)  
> **Hardware Target**: Ubuntu Linux, AMD Ryzen 5, 8 GB RAM (SQLite-first, deterministic Python, no mandatory GPU or cloud LLM).

---

## 1. Current Architecture & Reusable Modules

### Backend (`backend/app/`)
- **Discovery & Graph (Phase 1)**:
  - `app/core/database.py` (`InventoryStore`): Thread-safe in-memory service registry.
  - `app/graph/builder.py` & `app/graph/analyzer.py`: NetworkX `DiGraph` (`A -> B` means `A` depends on `B`), traversal (`get_direct_dependencies`, `get_transitive_dependencies`, `get_dependent_services`, `get_transitive_dependents`), cycle/missing-dependency detection.
- **Observability & Telemetry (Phase 2)**:
  - `app/telemetry/storage.py` (`TelemetryStorage`): SQLite WAL storage with indexed `metric_samples`, `traces`, `spans`, `logs`, `runtime_service_observations`, `runtime_health_evaluations`, and `runtime_dependencies`.
  - `app/telemetry/health_evaluator.py` (`RuntimeHealthEvaluator`): Deterministic `UNKNOWN` / `HEALTHY` / `DEGRADED` / `UNAVAILABLE` evaluation with `HealthEvidenceItem` provenance.
  - `app/telemetry/dependency_correlator.py` (`RuntimeDependencyCorrelator`): Classifies dependencies as `OBSERVED`, `DECLARED_ONLY`, or `UNVERIFIED`.
  - `app/telemetry/query_service.py` (`TelemetryQueryService`): Bounded, paginated queries for metrics, aggregations, traces, logs, and service summaries.

### Frontend (`src/`)
- `src/services/apiClient.ts` (`chronyxApi`): Typed client for all Phase 1 & Phase 2 endpoints.
- `src/components/DependencyGraph/`: Reusable `@xyflow/react` graph with deterministic BFS layout and node selection.
- `src/pages/Investigations/`: Existing UI shell ready to be connected to Phase 3 incident & RCA APIs.

---

## 2. Identified Gaps & Limitations
1. **No persistent incident model**: Failures detected by `RuntimeHealthEvaluator` are not yet tracked as incidents with lifecycle states (`Open`, `Investigating`, `Root cause identified`, `Resolved`, `False positive`).
2. **No cross-signal evidence correlation**: Metrics, logs, traces, health transitions, and dependency subgraphs are queried independently rather than correlated into a unified investigation window.
3. **No root-cause ranking**: No deterministic scoring model exists to distinguish root-cause candidates from downstream impacted services.

---

## 3. Proposed Phase 3 RCA Architecture

- **`backend/app/incidents/`** (Milestone 1):
  - `models.py`, `storage.py` (SQLite tables `incidents`, `incident_timeline`), `detector.py`, `service.py`, `app/api/incidents.py`.
- **`backend/app/rca/`** (Milestones 2–5):
  - `evidence_correlator.py` (M2): Correlates temporal, dependency, metric, trace, log, and health signals into traceable `CorrelatedEvidenceItem`s.
  - `scorer.py` & `engine.py` (M3): Deterministic 0–100 scoring across temporal precedence, dependency relevance, metric anomaly, trace evidence, log evidence, health transition, and evidence consistency. Outputs `High` / `Moderate` / `Low` / `Inconclusive` confidence.
  - `agents.py` & `orchestrator.py` (M4): Sequential pipeline `Incident -> Triage -> Telemetry -> Trace -> Logs -> Dependency Analysis -> RCA Synthesis` with step-level tracking and optional LLM abstraction (disabled by default).
  - `app/api/rca.py` (M5): `/api/v1/rca/investigate`, `/investigations`, `/investigations/{id}`, `/evidence`, `/graph`, `/timeline`, `/health`.

---

## 4. Risks & Mitigation
- **Double-counting correlated evidence**: Deduplicate by source record ID and dimension before scoring.
- **False causality**: Missing telemetry yields `Inconclusive`; parent-child spans alone never imply root cause.
- **8 GB RAM / SQLite contention**: Reuse single `TelemetryStorage` SQLite WAL database with bounded window queries and sequential agent execution.
