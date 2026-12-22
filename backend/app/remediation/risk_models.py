"""Pydantic v2 models for Phase 4 M2 risk and impact assessment."""

from datetime import datetime, timezone
from typing import Dict, List, Literal
import uuid

from pydantic import BaseModel, Field

from app.rca.candidates import ConfidenceLevel
from app.remediation.models import Reversibility

RiskLevel = Literal["LOW", "MODERATE", "HIGH", "CRITICAL"]


class ImpactScope(BaseModel):
    """Dependency-aware impact scope for a remediation target."""

    target_service_id: str
    direct_dependents: List[str] = Field(default_factory=list)
    transitive_dependents: List[str] = Field(default_factory=list)
    total_affected_count: int = 0
    criticality_note: str = "Service criticality metadata unavailable; treated conservatively."


class RiskAssessment(BaseModel):
    """Deterministic risk and impact assessment for a remediation recommendation."""

    assessment_id: str = Field(default_factory=lambda: f"risk-{uuid.uuid4().hex[:12]}")
    recommendation_id: str
    incident_id: str
    investigation_id: str
    target_service_id: str
    risk_score: float = Field(..., ge=0.0, le=100.0)
    risk_level: RiskLevel
    impact_scope: ImpactScope
    affected_services: List[str] = Field(default_factory=list)
    potential_failure_modes: List[str] = Field(default_factory=list)
    preconditions: List[str] = Field(default_factory=list)
    mitigations: List[str] = Field(default_factory=list)
    reversibility: Reversibility
    confidence: ConfidenceLevel
    scoring_breakdown: Dict[str, float] = Field(default_factory=dict)
    explanation: str
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
