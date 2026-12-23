"""Human-in-the-loop approval and authorization service."""

from datetime import datetime, timedelta, timezone
from typing import Optional

from app.remediation.approval_models import (
    ApprovalAuditEvent,
    ApprovalRequest,
    ApprovalStatus,
    AuthorizationResult,
    compute_payload_hash,
)
from app.remediation.approval_storage import ApprovalStorage
from app.remediation.recommendation_storage import RecommendationStorage
from app.remediation.risk_engine import RiskStorage


class ApprovalNotFoundError(LookupError):
    """Raised when an approval request is not found."""


class ApprovalConflictError(ValueError):
    """Raised on invalid state transitions, stale payloads, or missing prerequisites."""


class ApprovalService:
    """Manages approval requests, human decisions, and execution authorization."""

    def __init__(
        self,
        approval_storage: ApprovalStorage,
        rec_storage: RecommendationStorage,
        risk_storage: RiskStorage,
    ) -> None:
        self.approval_storage = approval_storage
        self.rec_storage = rec_storage
        self.risk_storage = risk_storage

    def create_approval(
        self,
        recommendation_id: str,
        requested_by: str,
        ttl_minutes: int = 60,
        now: Optional[datetime] = None,
    ) -> ApprovalRequest:
        rec = self.rec_storage.get_recommendation(recommendation_id)
        if rec is None:
            raise ApprovalNotFoundError(f"Recommendation '{recommendation_id}' not found.")
        if rec.status != "PROPOSED":
            raise ApprovalConflictError(
                f"Cannot request approval for recommendation in status '{rec.status}'."
            )

        risk = self.risk_storage.get_by_recommendation(recommendation_id)
        if risk is None:
            raise ApprovalConflictError(
                f"Risk assessment for recommendation '{recommendation_id}' does not exist."
            )

        payload_hash = compute_payload_hash(rec, risk)
        existing = self.approval_storage.find_pending_by_recommendation(recommendation_id)
        if existing is not None and existing.payload_hash == payload_hash:
            return existing

        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        req = ApprovalRequest(
            recommendation_id=rec.recommendation_id,
            incident_id=rec.incident_id,
            investigation_id=rec.investigation_id,
            risk_assessment_id=risk.assessment_id,
            target_service_id=rec.target_service_id,
            action_category=rec.action_category,
            requested_by=requested_by.strip(),
            requested_at=ts,
            expires_at=ts + timedelta(minutes=ttl_minutes),
            status=ApprovalStatus.PENDING,
            recommendation_snapshot=rec.model_dump(mode="json"),
            risk_assessment_snapshot=risk.model_dump(mode="json"),
            payload_hash=payload_hash,
            created_at=ts,
            updated_at=ts,
        )
        self.approval_storage.save_approval(req)
        self.approval_storage.add_audit_event(
            ApprovalAuditEvent(
                approval_id=req.approval_id,
                event_type="CREATED",
                actor=req.requested_by,
                timestamp=ts,
                reason="Approval request created.",
                metadata={"payload_hash": payload_hash},
            )
        )
        return req

    def _expire_if_needed(self, req: ApprovalRequest, now: datetime) -> ApprovalRequest:
        if req.status == ApprovalStatus.PENDING and now > req.expires_at:
            req.status = ApprovalStatus.EXPIRED
            req.updated_at = now
            self.approval_storage.save_approval(req)
            self.approval_storage.add_audit_event(
                ApprovalAuditEvent(
                    approval_id=req.approval_id,
                    event_type="EXPIRED",
                    actor="system",
                    timestamp=now,
                    reason="Approval request expired.",
                )
            )
        return req

    def approve(
        self,
        approval_id: str,
        decision_by: str,
        reason: str = "Approved by operator",
        now: Optional[datetime] = None,
    ) -> ApprovalRequest:
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        req = self.approval_storage.get_approval(approval_id)
        if req is None:
            raise ApprovalNotFoundError(f"Approval '{approval_id}' not found.")

        req = self._expire_if_needed(req, ts)
        if req.status != ApprovalStatus.PENDING:
            raise ApprovalConflictError(
                f"Cannot approve request in status '{req.status.value}'."
            )

        if decision_by.strip() == req.requested_by:
            raise ApprovalConflictError(
                "Requester cannot approve their own remediation request."
            )

        rec = self.rec_storage.get_recommendation(req.recommendation_id)
        risk = self.risk_storage.get_by_recommendation(req.recommendation_id)
        if rec is None or risk is None:
            raise ApprovalConflictError("Underlying recommendation or risk assessment is missing.")

        current_hash = compute_payload_hash(rec, risk)
        if current_hash != req.payload_hash:
            self.approval_storage.add_audit_event(
                ApprovalAuditEvent(
                    approval_id=req.approval_id,
                    event_type="STALE_PAYLOAD_REJECTED",
                    actor=decision_by.strip(),
                    timestamp=ts,
                    reason="Recommendation or risk assessment changed since approval was requested.",
                )
            )
            raise ApprovalConflictError(
                "Authorization payload is stale; create a new approval request."
            )

        req.status = ApprovalStatus.APPROVED
        req.decision_by = decision_by.strip()
        req.decision_at = ts
        req.decision_reason = reason.strip()
        req.updated_at = ts
        self.approval_storage.save_approval(req)
        self.approval_storage.add_audit_event(
            ApprovalAuditEvent(
                approval_id=req.approval_id,
                event_type="APPROVED",
                actor=req.decision_by,
                timestamp=ts,
                reason=req.decision_reason,
            )
        )
        return req

    def reject(
        self,
        approval_id: str,
        decision_by: str,
        reason: str,
        now: Optional[datetime] = None,
    ) -> ApprovalRequest:
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        req = self.approval_storage.get_approval(approval_id)
        if req is None:
            raise ApprovalNotFoundError(f"Approval '{approval_id}' not found.")

        req = self._expire_if_needed(req, ts)
        if req.status != ApprovalStatus.PENDING:
            raise ApprovalConflictError(
                f"Cannot reject request in status '{req.status.value}'."
            )

        req.status = ApprovalStatus.REJECTED
        req.decision_by = decision_by.strip()
        req.decision_at = ts
        req.decision_reason = reason.strip()
        req.updated_at = ts
        self.approval_storage.save_approval(req)
        self.approval_storage.add_audit_event(
            ApprovalAuditEvent(
                approval_id=req.approval_id,
                event_type="REJECTED",
                actor=req.decision_by,
                timestamp=ts,
                reason=req.decision_reason,
            )
        )
        return req

    def cancel(
        self,
        approval_id: str,
        actor: str,
        reason: str = "Cancelled by operator",
        now: Optional[datetime] = None,
    ) -> ApprovalRequest:
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        req = self.approval_storage.get_approval(approval_id)
        if req is None:
            raise ApprovalNotFoundError(f"Approval '{approval_id}' not found.")

        req = self._expire_if_needed(req, ts)
        if req.status != ApprovalStatus.PENDING:
            raise ApprovalConflictError(
                f"Cannot cancel request in status '{req.status.value}'."
            )

        req.status = ApprovalStatus.CANCELLED
        req.decision_by = actor.strip()
        req.decision_at = ts
        req.decision_reason = reason.strip()
        req.updated_at = ts
        self.approval_storage.save_approval(req)
        self.approval_storage.add_audit_event(
            ApprovalAuditEvent(
                approval_id=req.approval_id,
                event_type="CANCELLED",
                actor=req.decision_by,
                timestamp=ts,
                reason=req.decision_reason,
            )
        )
        return req

    def check_authorization(
        self, recommendation_id: str, now: Optional[datetime] = None
    ) -> AuthorizationResult:
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        req = self.approval_storage.find_latest_approved_for_recommendation(recommendation_id)
        if req is None:
            return AuthorizationResult(
                authorized=False,
                recommendation_id=recommendation_id,
                reason="No approved authorization found for recommendation.",
                checked_at=ts,
            )

        if ts > req.expires_at:
            return AuthorizationResult(
                authorized=False,
                approval_id=req.approval_id,
                recommendation_id=recommendation_id,
                reason="Approval has expired.",
                checked_at=ts,
            )

        rec = self.rec_storage.get_recommendation(recommendation_id)
        risk = self.risk_storage.get_by_recommendation(recommendation_id)
        if rec is None or risk is None:
            return AuthorizationResult(
                authorized=False,
                approval_id=req.approval_id,
                recommendation_id=recommendation_id,
                reason="Underlying recommendation or risk assessment missing.",
                checked_at=ts,
            )

        if compute_payload_hash(rec, risk) != req.payload_hash:
            return AuthorizationResult(
                authorized=False,
                approval_id=req.approval_id,
                recommendation_id=recommendation_id,
                reason="Recommendation or risk assessment modified after approval.",
                checked_at=ts,
            )

        return AuthorizationResult(
            authorized=True,
            approval_id=req.approval_id,
            recommendation_id=recommendation_id,
            reason="Valid human approval verified.",
            checked_at=ts,
        )
