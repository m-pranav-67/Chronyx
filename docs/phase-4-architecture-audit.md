# Chronyx (AstraQ) — Phase 4 Architecture & Safety Audit

> **Baseline**: `integration` (`9a62129`), `backend` (`1a1e130`), `frontend` (`534b94b`)  
> **Hardware Target**: Ubuntu Linux, AMD Ryzen 5, 8 GB RAM (SQLite-first, deterministic Python, no arbitrary shell execution).

---

## 1. Existing Phase 3 Capabilities
- **Incident Management** (`backend/app/incidents/`): `Incident`, `IncidentService`, `IncidentDetector`, `IncidentStorage` (SQLite WAL).
- **RCA Engine & Orchestrator** (`backend/app/rca/`): `EvidenceCorrelator`, `RCAEngine` (deterministic 0–100 scoring), `RCAOrchestrator`, `InvestigationStorage`.
- **Runtime Health & Graph** (`backend/app/telemetry/health_evaluator.py`, `backend/app/graph/`): `RuntimeHealthEvaluator` (`UNKNOWN` / `HEALTHY` / `DEGRADED` / `UNAVAILABLE`) and NetworkX dependency graph (`A -> B` means `A` depends on `B`).

---

## 2. Proposed Phase 4 Remediation Lifecycle
`RCAInvestigationResult → Recommendation Engine (M1) → Risk & Impact Assessment (M2) → Human Approval Workflow (M3) → Controlled Execution Adapter (M4) → Recovery Verification (M5) → Remediation Center UI (M6)`

---

## 3. Safety & Permission Model
1. **Allowlisted Actions Only**: Only explicitly registered, deterministic action categories (`restart_service`, `scale_service`, `restore_config`, `clear_resource`, `investigate_dependency`, `manual_escalation`) are permitted.
2. **No Arbitrary Shell Execution**: Neither users nor LLMs can supply raw shell commands.
3. **Mandatory Human Approval**: Execution requires an `APPROVED` record that is not expired, not cancelled, and whose recommendation payload has not been modified since approval.
4. **Dry-Run Default**: The default execution adapter operates in safe dry-run/simulation mode unless explicitly configured.
5. **Evidence-Backed Recovery**: `RECOVERED` is only assigned when post-execution `RuntimeHealthEvaluator` / telemetry confirms recovery; missing telemetry yields `INCONCLUSIVE`.

---

## 4. Milestone Sequence
- **M1**: Remediation Recommendation Engine (`backend/app/remediation/recommender.py`)
- **M2**: Risk & Impact Assessment (`backend/app/remediation/risk.py`)
- **M3**: Approval & Authorization Workflow (`backend/app/remediation/approvals.py`)
- **M4**: Controlled Execution Adapters (`backend/app/remediation/executor.py`)
- **M5**: Recovery Verification (`backend/app/remediation/verifier.py` + `/api/v1/remediation/*`)
- **M6**: Frontend Remediation Center (`/remediation` on `frontend`)
- **M7**: End-to-End Validation (Scenarios A–G) & Integration
