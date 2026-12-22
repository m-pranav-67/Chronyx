"""Pydantic v2 models for incident detection, management, and timelines."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, Field, field_validator


IncidentSeverity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
IncidentStatus = Literal[
    "OPEN",
    "INVESTIGATING",
    "ROOT_CAUSE_IDENTIFIED",
    "RESOLVED",
    "FALSE_POSITIVE",
]

ALLOWED_STATUS_TRANSITIONS: Dict[IncidentStatus, set[IncidentStatus]] = {
    "OPEN": {"INVESTIGATING", "ROOT_CAUSE_IDENTIFIED", "RESOLVED", "FALSE_POSITIVE"},
    "INVESTIGATING": {"ROOT_CAUSE_IDENTIFIED", "RESOLVED", "FALSE_POSITIVE", "OPEN"},
    "ROOT_CAUSE_IDENTIFIED": {"RESOLVED", "FALSE_POSITIVE", "INVESTIGATING"},
    "RESOLVED": {"OPEN"},
    "FALSE_POSITIVE": {"OPEN"},
}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware (UTC).")
    return dt.astimezone(timezone.utc)


class Incident(BaseModel):
    """Persistent incident record."""

    incident_id: str = Field(default_factory=lambda: f"inc-{uuid.uuid4().hex[:12]}")
    title: str = Field(..., min_length=1, max_length=256)
    description: str = Field(default="", max_length=4096)
    severity: IncidentSeverity = "MEDIUM"
    status: IncidentStatus = "OPEN"
    affected_services: List[str] = Field(..., min_length=1)
    trigger_source: str = Field(default="manual", min_length=1)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    detected_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None
    evidence_refs: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("started_at", "detected_at", "updated_at")
    @classmethod
    def validate_utc(cls, value: datetime) -> datetime:
        return _ensure_utc(value)

    @field_validator("resolved_at")
    @classmethod
    def validate_optional_utc(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        return _ensure_utc(value)


class IncidentCreateRequest(BaseModel):
    """Request payload for creating an incident."""

    title: str = Field(..., min_length=1, max_length=256)
    description: str = Field(default="", max_length=4096)
    severity: IncidentSeverity = "MEDIUM"
    affected_services: List[str] = Field(..., min_length=1)
    trigger_source: str = Field(default="manual", min_length=1)
    started_at: Optional[datetime] = None
    evidence_refs: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class IncidentUpdateRequest(BaseModel):
    """Request payload for updating an incident."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=256)
    description: Optional[str] = Field(default=None, max_length=4096)
    severity: Optional[IncidentSeverity] = None
    status: Optional[IncidentStatus] = None
    affected_services: Optional[List[str]] = None
    evidence_refs: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None


class IncidentTimelineEvent(BaseModel):
    """Single traceable event in an incident's timeline."""

    event_id: str = Field(default_factory=lambda: f"evt-{uuid.uuid4().hex[:12]}")
    incident_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    event_type: str
    description: str
    source_ref: str
    service_id: Optional[str] = None
