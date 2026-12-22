# Chronyx (AstraQ) — Deterministic Root Cause Analysis (Phase 3, M3)

## Scoring Dimensions (`backend/app/rca/scorer.py`)
Default weights sum to `100.0`:
- `temporal_precedence`: `20.0` (supporting evidence observed at or before `incident.started_at`)
- `dependency_relevance`: `20.0` (candidate has downstream dependents in `affected_services` via `nx.ancestors`)
- `metric_anomaly`: `15.0`
- `trace_evidence`: `15.0` (error spans/traces)
- `log_evidence`: `15.0` (`ERROR`/`CRITICAL` logs)
- `health_transition`: `10.0` (`DEGRADED`/`UNAVAILABLE` health)
- `evidence_consistency`: `5.0` (`>= 2` distinct evidence types)

Contradicting `HEALTHY` observations subtract `10.0` per item.

## Confidence Classification
- **`HIGH`**: `>= 3` distinct evidence types, `>= 3` supporting items, and no contradicting evidence.
- **`MODERATE`**: `>= 2` distinct evidence types and `>= 2` supporting items.
- **`LOW`**: `>= 1` supporting item.
- **`INCONCLUSIVE`**: `0` supporting items (returns `primary_root_cause=None`).

## Propagation Analysis (`backend/app/rca/engine.py`)
In `A -> B` (`A` depends on `B`), a failure in `B` propagates to `A` along the reversed dependency shortest path `[B, ..., A]`, tagged `OBSERVED` or `DECLARED_ONLY`.
