"""Pydantic v2 models for recovery verification and rollback tracking."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field

from app.rca.candidates import ConfidenceLevel


class RecoveryStatus(str, Enum):
    """Evidence-backed service recovery states."""

    PENDING = "PENDING"
    VERIFYING = "VERIFYING"
    RECOVERED = "RECOVERED"
    NOT_RECOVERED = "NOT_RECOVERED"
    PARTIALLY_RECOVERED = "PARTIALLY_RECOVERED"
    INCONCLUSIVE = "INCONCLUSIVE"
    REGRESSION_DETECTED = "REGRESSION_DETECTED"


class RollbackStatus(str, Enum):
    """Lifecycle states for rollback tracking."""

    NOT_REQUIRED = "NOT_REQUIRED"
    RECOMMENDED = "RECOMMENDED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    EXECUTION_PENDING = "EXECUTION_PENDING"
    EXECUTING = "EXECUTING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    INCONCLUSIVE = "INCONCLUSIVE"


class RecoveryVerification(BaseModel):
    """Result of verifying service recovery after remediation execution."""

    verification_id: str = Field(default_factory=lambda: f"ver-{uuid.uuid4().hex[:12]}")
    execution_id: str
    recommendation_id: str
    incident_id: str
    target_service_id: str
    verification_status: RecoveryStatus
    evidence_references: List[str] = Field(default_factory=list)
    health_before: str = "UNKNOWN"
    health_after: str = "UNKNOWN"
    verification_checks: Dict[str, bool] = Field(default_factory=dict)
    confidence: ConfidenceLevel = "INCONCLUSIVE"
    explanation: str
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RollbackRecord(BaseModel):
    """Persistent rollback recommendation and tracking record."""

    rollback_id: str = Field(default_factory=lambda: f"rbk-{uuid.uuid4().hex[:12]}")
    execution_id: str
    recommendation_id: str
    target_service_id: str
    reason: str
    trigger: str
    rollback_status: RollbackStatus = RollbackStatus.RECOMMENDED
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    proposed_action: str
    approval_id: Optional[str] = None
    rollback_execution_id: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RollbackAuditEvent(BaseModel):
    """Append-only audit event for rollback lifecycle."""

    event_id: str = Field(default_factory=lambda: f"revt-{uuid.uuid4().hex[:12]}")
    rollback_id: str
    event_type: str
    actor: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reason: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CreateRollbackRequest(BaseModel):
    """API request to recommend a rollback for an execution."""

    reason: str = Field(..., min_length=1)
    trigger: str = Field(default="manual_or_regression")


class UpdateRollbackStatusRequest(BaseModel):
    """API request to update rollback status."""

    status: RollbackStatus
    actor: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    approval_id: Optional[str] = None


class RecoverySummaryResponse(BaseModel):
    """Combined recovery overview for a recommendation."""

    recommendation_id: str
    verifications: List[RecoveryVerification] = Field(default_factory=list)
    rollbacks: List[RollbackRecord] = Field(default_factory=list)
