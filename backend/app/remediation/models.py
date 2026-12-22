"""Pydantic v2 models for Phase 4 remediation recommendations."""

from datetime import datetime, timezone
from typing import List, Literal, Optional
import uuid

from pydantic import BaseModel, Field

from app.rca.candidates import ConfidenceLevel

ActionCategory = Literal[
    "SERVICE_RESTART",
    "SERVICE_SCALE",
    "DEPENDENCY_INVESTIGATION",
    "CONFIGURATION_RESTORE",
    "RESOURCE_RECOVERY",
    "MANUAL_INVESTIGATION",
]

Reversibility = Literal[
    "REVERSIBLE",
    "PARTIALLY_REVERSIBLE",
    "IRREVERSIBLE",
    "UNKNOWN",
]

RecommendationStatus = Literal["PROPOSED", "SUPERSEDED", "DISMISSED"]


class RemediationRecommendation(BaseModel):
    """Evidence-backed remediation recommendation."""

    recommendation_id: str = Field(default_factory=lambda: f"rec-{uuid.uuid4().hex[:12]}")
    incident_id: str
    investigation_id: str
    target_service_id: str
    action_category: ActionCategory
    title: str
    description: str
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    expected_outcome: str
    preconditions: List[str] = Field(default_factory=list)
    potential_side_effects: List[str] = Field(default_factory=list)
    confidence: ConfidenceLevel = "INCONCLUSIVE"
    reversibility: Reversibility = "UNKNOWN"
    status: RecommendationStatus = "PROPOSED"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RecommendationCollection(BaseModel):
    """Result of generating remediation recommendations for an investigation."""

    incident_id: str
    investigation_id: str
    recommendations: List[RemediationRecommendation] = Field(default_factory=list)
    total_count: int = 0
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    warnings: List[str] = Field(default_factory=list)
    missing_evidence_indicators: List[str] = Field(default_factory=list)
