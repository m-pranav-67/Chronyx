"""Pydantic v2 models for RCA candidates, propagation paths, and investigation results."""

from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional
import uuid

from pydantic import BaseModel, Field

from app.rca.models import InvestigationWindow

CandidateClassification = Literal[
    "ROOT_CAUSE",
    "CONTRIBUTING_FACTOR",
    "IMPACTED_SERVICE",
    "CORRELATED_SYMPTOM",
]

ConfidenceLevel = Literal["HIGH", "MODERATE", "LOW", "INCONCLUSIVE"]


class RCACandidate(BaseModel):
    """Scored root-cause candidate."""

    candidate_id: str = Field(default_factory=lambda: f"cand-{uuid.uuid4().hex[:10]}")
    service_id: str
    candidate_type: str
    classification: CandidateClassification
    score: float = Field(..., ge=0.0, le=100.0)
    confidence: ConfidenceLevel
    scoring_breakdown: Dict[str, float] = Field(default_factory=dict)
    supporting_evidence_ids: List[str] = Field(default_factory=list)
    contradicting_evidence_ids: List[str] = Field(default_factory=list)
    explanation: str
    limitations: List[str] = Field(default_factory=list)


class PropagationPath(BaseModel):
    """Plausible failure propagation path from root cause to impacted service."""

    source_service: str
    destination_service: str
    ordered_path: List[str]
    relationship_type: Literal["OBSERVED", "DECLARED_ONLY"]
    evidence_ids: List[str] = Field(default_factory=list)


class RCAInvestigationResult(BaseModel):
    """Complete deterministic RCA investigation result."""

    incident_id: str
    investigation_id: str = Field(default_factory=lambda: f"inv-{uuid.uuid4().hex[:12]}")
    investigated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    investigation_window: InvestigationWindow
    primary_root_cause: Optional[RCACandidate] = None
    ranked_candidates: List[RCACandidate] = Field(default_factory=list)
    affected_services: List[str] = Field(default_factory=list)
    probable_propagation_path: List[PropagationPath] = Field(default_factory=list)
    supporting_evidence: List[str] = Field(default_factory=list)
    contradicting_evidence: List[str] = Field(default_factory=list)
    overall_confidence: ConfidenceLevel = "INCONCLUSIVE"
    investigation_warnings: List[str] = Field(default_factory=list)
