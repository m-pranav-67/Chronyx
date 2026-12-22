"""Remediation recommendation API endpoints (Phase 4, M1)."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel

from app.core.database import InventoryStore, get_inventory_store
from app.incidents.storage import IncidentStorage, get_incident_storage
from app.rca.investigation_storage import InvestigationStorage, get_investigation_storage
from app.remediation.impact_analyzer import ImpactAnalyzer
from app.remediation.models import (
    RecommendationCollection,
    RecommendationStatus,
    RemediationRecommendation,
)
from app.remediation.recommendation_engine import RecommendationEngine
from app.remediation.recommendation_storage import (
    RecommendationStorage,
    get_recommendation_storage,
)
from app.remediation.risk_engine import RiskEngine, RiskStorage, get_risk_storage
from app.remediation.risk_models import RiskAssessment, RiskLevel
from app.telemetry.query_service import PaginatedResponse

router = APIRouter(prefix="/remediation", tags=["remediation"])


class GenerateRecommendationsRequest(BaseModel):
    """Request payload to generate remediation recommendations."""

    incident_id: str
    investigation_id: str


def get_recommendation_engine(
    storage: RecommendationStorage = Depends(get_recommendation_storage),
) -> RecommendationEngine:
    """FastAPI dependency provider for RecommendationEngine."""
    return RecommendationEngine(storage=storage)


@router.post(
    "/recommendations/generate",
    response_model=RecommendationCollection,
    status_code=status.HTTP_201_CREATED,
)
def generate_recommendations(
    payload: GenerateRecommendationsRequest,
    incident_storage: IncidentStorage = Depends(get_incident_storage),
    investigation_storage: InvestigationStorage = Depends(get_investigation_storage),
    engine: RecommendationEngine = Depends(get_recommendation_engine),
) -> RecommendationCollection:
    """Generate evidence-backed remediation recommendations for an investigation."""
    incident = incident_storage.get_incident(payload.incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{payload.incident_id}' not found.",
        )
    investigation = investigation_storage.get_investigation(payload.investigation_id)
    if investigation is None or investigation.incident_id != payload.incident_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{payload.investigation_id}' not found for incident '{payload.incident_id}'.",
        )
    return engine.generate(incident, investigation)


@router.get("/recommendations", response_model=PaginatedResponse[RemediationRecommendation])
def list_recommendations(
    incident_id: Optional[str] = None,
    investigation_id: Optional[str] = None,
    target_service_id: Optional[str] = None,
    rec_status: Optional[RecommendationStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: RecommendationStorage = Depends(get_recommendation_storage),
) -> PaginatedResponse[RemediationRecommendation]:
    """List persisted remediation recommendations with filtering and pagination."""
    items, has_more = storage.list_recommendations(
        incident_id=incident_id,
        investigation_id=investigation_id,
        target_service_id=target_service_id,
        status=rec_status,
        limit=limit,
        offset=offset,
    )
    return PaginatedResponse(
        items=items,
        limit=limit,
        offset=offset,
        returned_count=len(items),
        has_more=has_more,
    )


@router.get("/recommendations/{recommendation_id}", response_model=RemediationRecommendation)
def get_recommendation(
    recommendation_id: str,
    storage: RecommendationStorage = Depends(get_recommendation_storage),
) -> RemediationRecommendation:
    """Retrieve a single remediation recommendation by ID."""
    rec = storage.get_recommendation(recommendation_id)
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation '{recommendation_id}' not found.",
        )
    return rec


def get_risk_engine(
    risk_storage: RiskStorage = Depends(get_risk_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> RiskEngine:
    """FastAPI dependency provider for RiskEngine."""
    return RiskEngine(storage=risk_storage, impact_analyzer=ImpactAnalyzer(inventory_store))


@router.post(
    "/recommendations/{recommendation_id}/assess-risk",
    response_model=RiskAssessment,
    status_code=status.HTTP_201_CREATED,
)
def assess_recommendation_risk(
    recommendation_id: str,
    rec_storage: RecommendationStorage = Depends(get_recommendation_storage),
    risk_engine: RiskEngine = Depends(get_risk_engine),
) -> RiskAssessment:
    """Assess risk and dependency impact for a remediation recommendation."""
    rec = rec_storage.get_recommendation(recommendation_id)
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation '{recommendation_id}' not found.",
        )
    return risk_engine.assess(rec)


@router.get("/recommendations/{recommendation_id}/risk", response_model=RiskAssessment)
def get_recommendation_risk(
    recommendation_id: str,
    risk_storage: RiskStorage = Depends(get_risk_storage),
) -> RiskAssessment:
    """Retrieve persisted risk assessment for a recommendation."""
    assessment = risk_storage.get_by_recommendation(recommendation_id)
    if assessment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Risk assessment for '{recommendation_id}' not found.",
        )
    return assessment


@router.get("/risk-assessments", response_model=PaginatedResponse[RiskAssessment])
def list_risk_assessments(
    incident_id: Optional[str] = None,
    risk_level: Optional[RiskLevel] = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    risk_storage: RiskStorage = Depends(get_risk_storage),
) -> PaginatedResponse[RiskAssessment]:
    """List persisted risk assessments with filtering and pagination."""
    items, has_more = risk_storage.list_assessments(
        incident_id=incident_id, risk_level=risk_level, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=items,
        limit=limit,
        offset=offset,
        returned_count=len(items),
        has_more=has_more,
    )
