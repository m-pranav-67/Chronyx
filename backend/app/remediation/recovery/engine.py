"""Deterministic recovery verification and rollback tracking engine."""

from datetime import datetime, timezone
from typing import List, Optional

from app.rca.candidates import ConfidenceLevel
from app.remediation.execution.models import ExecutionMode
from app.remediation.execution.storage import ExecutionStorage
from app.remediation.recommendation_storage import RecommendationStorage
from app.remediation.recovery.models import (
    RecoveryStatus,
    RecoveryVerification,
    RollbackAuditEvent,
    RollbackRecord,
    RollbackStatus,
)
from app.remediation.recovery.storage import RecoveryStorage
from app.telemetry.health_evaluator import RuntimeHealthEvaluator


class RecoveryNotFoundError(LookupError):
    """Raised when an execution, verification, or rollback record is not found."""


class RecoveryConflictError(ValueError):
    """Raised on invalid rollback state transitions."""


class RecoveryVerificationEngine:
    """Verifies service recovery from fresh telemetry and tracks rollbacks."""

    def __init__(
        self,
        recovery_storage: RecoveryStorage,
        exec_storage: ExecutionStorage,
        rec_storage: RecommendationStorage,
        health_evaluator: RuntimeHealthEvaluator,
    ) -> None:
        self.recovery_storage = recovery_storage
        self.exec_storage = exec_storage
        self.rec_storage = rec_storage
        self.health_evaluator = health_evaluator

    def verify_recovery(
        self, execution_id: str, now: Optional[datetime] = None
    ) -> RecoveryVerification:
        existing = self.recovery_storage.get_verification_by_execution(execution_id)
        if existing is not None:
            return existing

        exec_req = self.exec_storage.get_execution(execution_id)
        if exec_req is None:
            raise RecoveryNotFoundError(f"Execution '{execution_id}' not found.")

        rec = self.rec_storage.get_recommendation(exec_req.recommendation_id)
        incident_id = rec.incident_id if rec else "unknown"
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

        eval_after = self.health_evaluator.evaluate_service(exec_req.target_service_id, now=ts)
        evidence_refs = [
            item.record_id for item in eval_after.evidence if item.record_id is not None
        ]

        status: RecoveryStatus
        confidence: ConfidenceLevel
        if exec_req.execution_mode == ExecutionMode.SIMULATION:
            # Simulation never proves real recovery
            status = RecoveryStatus.INCONCLUSIVE
            confidence = "INCONCLUSIVE"
            explanation = "Execution ran in SIMULATION mode; real service recovery cannot be claimed."
        elif eval_after.status == "HEALTHY":
            status = RecoveryStatus.RECOVERED
            confidence = "HIGH" if len(evidence_refs) >= 2 else "MODERATE"
            explanation = f"Fresh telemetry confirms '{exec_req.target_service_id}' is HEALTHY."
        elif eval_after.status == "UNAVAILABLE":
            status = RecoveryStatus.NOT_RECOVERED
            confidence = "HIGH"
            explanation = f"Service '{exec_req.target_service_id}' remains UNAVAILABLE after execution."
        elif eval_after.status == "DEGRADED":
            status = RecoveryStatus.PARTIALLY_RECOVERED
            confidence = "MODERATE"
            explanation = f"Service '{exec_req.target_service_id}' is DEGRADED: {eval_after.reason}"
        else:
            status = RecoveryStatus.INCONCLUSIVE
            confidence = "INCONCLUSIVE"
            explanation = f"Telemetry is missing or stale ({eval_after.reason})."

        ver = RecoveryVerification(
            execution_id=exec_req.execution_id,
            recommendation_id=exec_req.recommendation_id,
            incident_id=incident_id,
            target_service_id=exec_req.target_service_id,
            verification_status=status,
            evidence_references=evidence_refs,
            health_before="UNKNOWN",
            health_after=eval_after.status,
            verification_checks={
                "telemetry_fresh": eval_after.status != "UNKNOWN",
                "target_healthy": eval_after.status == "HEALTHY",
                "non_simulation": exec_req.execution_mode != ExecutionMode.SIMULATION,
            },
            confidence=confidence,
            explanation=explanation,
            started_at=ts,
            completed_at=ts,
        )
        self.recovery_storage.save_verification(ver)
        return ver

    def recommend_rollback(
        self, execution_id: str, reason: str, trigger: str = "manual_or_regression"
    ) -> RollbackRecord:
        exec_req = self.exec_storage.get_execution(execution_id)
        if exec_req is None:
            raise RecoveryNotFoundError(f"Execution '{execution_id}' not found.")

        rec = self.rec_storage.get_recommendation(exec_req.recommendation_id)
        reversibility = rec.reversibility if rec else "UNKNOWN"
        initial_status = (
            RollbackStatus.RECOMMENDED
            if reversibility in ("REVERSIBLE", "PARTIALLY_REVERSIBLE")
            else RollbackStatus.INCONCLUSIVE
        )
        rbk = RollbackRecord(
            execution_id=exec_req.execution_id,
            recommendation_id=exec_req.recommendation_id,
            target_service_id=exec_req.target_service_id,
            reason=reason.strip(),
            trigger=trigger,
            rollback_status=initial_status,
            proposed_action=f"Rollback {exec_req.action_category} on {exec_req.target_service_id}",
        )
        self.recovery_storage.save_rollback(rbk)
        self.recovery_storage.add_rollback_audit(
            RollbackAuditEvent(
                rollback_id=rbk.rollback_id,
                event_type="RECOMMENDED",
                actor="system",
                reason=rbk.reason,
            )
        )
        return rbk

    def update_rollback_status(
        self,
        rollback_id: str,
        new_status: RollbackStatus,
        actor: str,
        reason: str,
        approval_id: Optional[str] = None,
    ) -> RollbackRecord:
        rbk = self.recovery_storage.get_rollback(rollback_id)
        if rbk is None:
            raise RecoveryNotFoundError(f"Rollback '{rollback_id}' not found.")
        if new_status == RollbackStatus.APPROVED and not approval_id:
            raise RecoveryConflictError("approval_id is required to mark rollback APPROVED.")
        rbk.rollback_status = new_status
        if approval_id:
            rbk.approval_id = approval_id
        rbk.updated_at = datetime.now(timezone.utc)
        self.recovery_storage.save_rollback(rbk)
        self.recovery_storage.add_rollback_audit(
            RollbackAuditEvent(
                rollback_id=rbk.rollback_id,
                event_type=new_status.value,
                actor=actor.strip(),
                reason=reason.strip(),
            )
        )
        return rbk
