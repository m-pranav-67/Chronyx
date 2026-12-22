"""Pydantic v2 models for controlled remediation execution."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
import uuid

from pydantic import BaseModel, Field


class ExecutionStatus(str, Enum):
    """Lifecycle states for a remediation execution request."""

    QUEUED = "QUEUED"
    VALIDATING = "VALIDATING"
    REJECTED = "REJECTED"
    SIMULATED = "SIMULATED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"
    INCONCLUSIVE = "INCONCLUSIVE"


class ExecutionMode(str, Enum):
    """Execution mode: SIMULATION (default) or CONTROLLED."""

    SIMULATION = "SIMULATION"
    CONTROLLED = "CONTROLLED"


class PreflightCheckResult(BaseModel):
    """Result of preflight safety and authorization checks."""

    passed: bool
    checks: Dict[str, bool] = Field(default_factory=dict)
    failures: List[str] = Field(default_factory=list)
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExecutionRequest(BaseModel):
    """Persistent remediation execution request."""

    execution_id: str = Field(default_factory=lambda: f"exec-{uuid.uuid4().hex[:12]}")
    recommendation_id: str
    approval_id: str
    risk_assessment_id: str
    target_service_id: str
    action_category: str
    execution_mode: ExecutionMode = ExecutionMode.SIMULATION
    requested_by: str
    requested_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: ExecutionStatus = ExecutionStatus.QUEUED
    idempotency_key: str
    approved_payload_hash: str
    adapter_id: str = "simulation-adapter"
    preflight_result: Optional[PreflightCheckResult] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExecutionResult(BaseModel):
    """Outcome of a remediation execution attempt."""

    execution_id: str
    status: ExecutionStatus
    started_at: datetime
    completed_at: datetime
    adapter_id: str
    execution_mode: ExecutionMode
    output_summary: str
    structured_result: Dict[str, Any] = Field(default_factory=dict)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    side_effects: List[str] = Field(default_factory=list)
    verification_required: bool = True


class ExecutionAuditEvent(BaseModel):
    """Append-only audit event for execution lifecycle."""

    event_id: str = Field(default_factory=lambda: f"eevt-{uuid.uuid4().hex[:12]}")
    execution_id: str
    event_type: str
    actor: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reason: str
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CreateExecutionRequest(BaseModel):
    """API request to queue a remediation execution."""

    recommendation_id: str
    requested_by: str = Field(..., min_length=1)
    execution_mode: ExecutionMode = ExecutionMode.SIMULATION
    adapter_id: str = "simulation-adapter"
    idempotency_key: Optional[str] = None
