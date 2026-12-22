"""Pydantic v2 models for RCA evidence correlation."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, Field, field_validator


EvidenceType = Literal[
    "METRIC",
    "LOG",
    "TRACE",
    "SPAN",
    "HEALTH",
    "DECLARED_DEPENDENCY",
    "OBSERVED_DEPENDENCY",
    "INCIDENT_EVENT",
]

ReliabilityLevel = Literal["HIGH", "MEDIUM", "LOW"]


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware (UTC).")
    return dt.astimezone(timezone.utc)


class InvestigationWindow(BaseModel):
    """UTC time window for evidence correlation."""

    start_time: datetime
    end_time: datetime

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_utc(cls, value: datetime) -> datetime:
        return _ensure_utc(value)


class CorrelatedEvidenceItem(BaseModel):
    """Single traceable evidence item linked to a real database or graph record."""

    evidence_id: str = Field(default_factory=lambda: f"ev-{uuid.uuid4().hex[:12]}")
    incident_id: str
    evidence_type: EvidenceType
    service_id: str
    timestamp: datetime
    source_record_id: str
    description: str
    observed_value: Optional[float | str] = None
    severity: str = "INFO"
    correlation_reason: str
    reliability: ReliabilityLevel = "HIGH"
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def validate_utc(cls, value: datetime) -> datetime:
        return _ensure_utc(value)


class EvidenceCollection(BaseModel):
    """Structured investigation evidence collection for an incident."""

    incident_id: str
    window: InvestigationWindow
    affected_services: List[str] = Field(default_factory=list)
    relevant_services: List[str] = Field(default_factory=list)
    items: List[CorrelatedEvidenceItem] = Field(default_factory=list)
    counts_by_type: Dict[str, int] = Field(default_factory=dict)
    missing_data_indicators: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
