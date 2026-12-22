"""Evidence and runtime dependency data models for Phase 2, M3."""

from datetime import datetime, timezone
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from app.telemetry.models import RuntimeHealthState

DependencyClassification = Literal["OBSERVED", "DECLARED_ONLY", "UNVERIFIED"]


class HealthEvidenceItem(BaseModel):
    """Explainable evidence item backing a runtime health determination."""

    evidence_type: str
    source: str
    observed_value: Optional[float | str] = None
    threshold: Optional[float | str] = None
    timestamp: datetime
    rule: str
    explanation: str
    record_id: Optional[str] = None


class RuntimeHealthEvaluation(BaseModel):
    """Detailed runtime health evaluation for a service."""

    service_id: str
    status: RuntimeHealthState = "UNKNOWN"
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_observed_at: Optional[datetime] = None
    evidence_count: int = 0
    reason: str
    evidence: List[HealthEvidenceItem] = Field(default_factory=list)
    staleness_seconds: Optional[float] = None
    evaluation_version: str = "m3.v1"


class RuntimeDependencyRecord(BaseModel):
    """Runtime dependency relationship with provenance classification."""

    source_service_id: str
    target_service_id: str
    relationship_type: str = "depends_on"
    evidence_type: str
    classification: DependencyClassification
    first_observed_at: Optional[datetime] = None
    last_observed_at: Optional[datetime] = None
    observation_count: int = 0
    trace_ids: List[str] = Field(default_factory=list)
    span_ids: List[str] = Field(default_factory=list)
    evidence_summary: str
