"""Pydantic v2 models for Phase 4 M3 human approval and authorization workflow."""

from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
from typing import Any, Dict, Optional
import uuid

from pydantic import BaseModel, Field

from app.remediation.models import RemediationRecommendation
from app.remediation.risk_models import RiskAssessment


class ApprovalStatus(str, Enum):
    """Lifecycle states for a remediation approval request."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


def compute_payload_hash(rec: RemediationRecommendation, risk: RiskAssessment) -> str:
    """Compute deterministic SHA-256 hash over authorization-relevant fields."""
    canonical = {
        "recommendation_id": rec.recommendation_id,
        "incident_id": rec.incident_id,
        "investigation_id": rec.investigation_id,
        "target_service_id": rec.target_service_id,
        "action_category": rec.action_category,
        "status": rec.status,
        "reversibility": rec.reversibility,
        "risk_assessment_id": risk.assessment_id,
        "risk_score": risk.risk_score,
        "risk_level": risk.risk_level,
    }
    encoded = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


class ApprovalRequest(BaseModel):
    """Persistent human-in-the-loop approval request."""

    approval_id: str = Field(default_factory=lambda: f"apr-{uuid.uuid4().hex[:12]}")
    recommendation_id: str
    incident_id: str
    investigation_id: str
    risk_assessment_id: str
    target_service_id: str
    action_category: str
    requested_by: str
    requested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    status: ApprovalStatus = ApprovalStatus.PENDING
    recommendation_snapshot: Dict[str, Any]
    risk_assessment_snapshot: Dict[str, Any]
    payload_hash: str
    decision_by: Optional[str] = None
    decision_at: Optional[datetime] = None
    decision_reason: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApprovalAuditEvent(BaseModel):
    """Append-only audit event for approval lifecycle."""

    event_id: str = Field(default_factory=lambda: f"aevt-{uuid.uuid4().hex[:12]}")
    approval_id: str
    event_type: str
    actor: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reason: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AuthorizationResult(BaseModel):
    """Explicit authorization check result for future execution."""

    authorized: bool
    approval_id: Optional[str] = None
    recommendation_id: str
    reason: str
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CreateApprovalRequest(BaseModel):
    """API request to create an approval request."""

    recommendation_id: str
    requested_by: str = Field(..., min_length=1)
    ttl_minutes: int = Field(default=60, ge=1, le=1440)


class ApproveDecisionRequest(BaseModel):
    """API request to approve a pending request."""

    decision_by: str = Field(..., min_length=1)
    reason: str = Field(default="Approved by operator")


class RejectDecisionRequest(BaseModel):
    """API request to reject a pending request."""

    decision_by: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)


class CancelApprovalRequest(BaseModel):
    """API request to cancel a pending request."""

    actor: str = Field(..., min_length=1)
    reason: str = Field(default="Cancelled by operator")
