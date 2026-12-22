"""Pydantic v2 models for agentic RCA investigation orchestration."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, Field

from app.rca.candidates import RCAInvestigationResult

InvestigationStatus = Literal[
    "PENDING",
    "RUNNING",
    "PARTIALLY_COMPLETED",
    "COMPLETED",
    "FAILED",
]

StageStatus = Literal["PENDING", "RUNNING", "COMPLETED", "SKIPPED", "FAILED"]


class StageExecutionRecord(BaseModel):
    """Execution record for a single investigation agent stage."""

    stage_name: str
    status: StageStatus = "PENDING"
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    evidence_refs: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    error: Optional[str] = None
    output_summary: Dict[str, Any] = Field(default_factory=dict)


class InvestigationRecord(BaseModel):
    """Persistent record of an orchestrated RCA investigation."""

    investigation_id: str = Field(default_factory=lambda: f"inv-{uuid.uuid4().hex[:12]}")
    incident_id: str
    status: InvestigationStatus = "PENDING"
    current_stage: Optional[str] = None
    stages: List[StageExecutionRecord] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    rca_result: Optional[RCAInvestigationResult] = None
    warnings: List[str] = Field(default_factory=list)
    error: Optional[str] = None
