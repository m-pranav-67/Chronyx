# Chronyx (AstraQ) — Human Approval & Authorization Workflow (Phase 4, M3)

## Lifecycle & State Machine
`PENDING` → `APPROVED` | `REJECTED` | `CANCELLED` | `EXPIRED`

- **Snapshot & Hash Integrity**: `compute_payload_hash()` computes a SHA-256 hash over authorization-relevant fields of `RemediationRecommendation` and `RiskAssessment`. If either changes after request creation, approval is rejected as stale.
- **No Execution in M3**: `GET /remediation/recommendations/{id}/authorization` only verifies permission; no remediation actions are executed.
- **Identity Trust Boundary**: `requested_by` and `decision_by` are explicit API fields; Chronyx does not yet include an external identity provider.
