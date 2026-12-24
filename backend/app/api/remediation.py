"""Remediation recommendation API endpoints (Phase 4, M1)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.auth import require_permissions
from app.auth.models import UserPublic
from app.auth.rbac import Permission
from pydantic import BaseModel

from app.api.telemetry import get_health_evaluator
from app.core.database import InventoryStore, get_inventory_store
from app.telemetry.health_evaluator import RuntimeHealthEvaluator
from app.incidents.storage import IncidentStorage, get_incident_storage
from app.rca.investigation_storage import InvestigationStorage, get_investigation_storage
from app.remediation.approval_models import (
    ApprovalAuditEvent,
    ApprovalRequest,
    ApprovalStatus,
    ApproveDecisionRequest,
    AuthorizationResult,
    CancelApprovalRequest,
    CreateApprovalRequest,
    RejectDecisionRequest,
)
from app.remediation.approval_service import (
    ApprovalConflictError,
    ApprovalNotFoundError,
    ApprovalService,
)
from app.remediation.approval_storage import ApprovalStorage, get_approval_storage
from app.remediation.execution.models import (
    CreateExecutionRequest,
    ExecutionAuditEvent,
    ExecutionRequest,
    ExecutionResult,
    ExecutionStatus,
)
from app.remediation.execution.service import (
    ExecutionConflictError,
    ExecutionNotFoundError,
    ExecutionService,
)
from app.remediation.execution.storage import ExecutionStorage, get_execution_storage
from app.remediation.recovery.engine import RecoveryConflictError, RecoveryNotFoundError, RecoveryVerificationEngine
from app.remediation.recovery.models import CreateRollbackRequest, RecoverySummaryResponse, RecoveryVerification, RollbackAuditEvent, RollbackRecord, UpdateRollbackStatusRequest
from app.remediation.recovery.storage import RecoveryStorage, get_recovery_storage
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

router = APIRouter(
    prefix="/remediation",
    tags=["remediation"],
    dependencies=[Depends(require_permissions(Permission.APPROVALS_READ))],
)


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


def get_approval_service(
    approval_storage: ApprovalStorage = Depends(get_approval_storage),
    rec_storage: RecommendationStorage = Depends(get_recommendation_storage),
    risk_storage: RiskStorage = Depends(get_risk_storage),
) -> ApprovalService:
    """FastAPI dependency provider for ApprovalService."""
    return ApprovalService(
        approval_storage=approval_storage,
        rec_storage=rec_storage,
        risk_storage=risk_storage,
    )


@router.post("/approvals", response_model=ApprovalRequest, status_code=status.HTTP_201_CREATED)
def create_approval_request(
    payload: CreateApprovalRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_CREATE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Create a pending human approval request for a recommendation."""
    try:
        return service.create_approval(
            recommendation_id=payload.recommendation_id,
            requested_by=current_user.user_id,
            ttl_minutes=payload.ttl_minutes,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/approvals", response_model=PaginatedResponse[ApprovalRequest])
def list_approvals(
    recommendation_id: Optional[str] = None,
    apr_status: Optional[ApprovalStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: ApprovalStorage = Depends(get_approval_storage),
) -> PaginatedResponse[ApprovalRequest]:
    """List approval requests with filtering and pagination."""
    items, has_more = storage.list_approvals(
        recommendation_id=recommendation_id,
        status=apr_status.value if apr_status else None,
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


@router.get("/approvals/{approval_id}", response_model=ApprovalRequest)
def get_approval(
    approval_id: str,
    storage: ApprovalStorage = Depends(get_approval_storage),
) -> ApprovalRequest:
    """Retrieve an approval request by ID."""
    req = storage.get_approval(approval_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval '{approval_id}' not found.",
        )
    return req


@router.post("/approvals/{approval_id}/approve", response_model=ApprovalRequest)
def approve_request(
    approval_id: str,
    payload: ApproveDecisionRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_DECIDE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Record an explicit human approval decision."""
    try:
        return service.approve(
            approval_id=approval_id,
            decision_by=current_user.user_id,
            reason=payload.reason,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/approvals/{approval_id}/reject", response_model=ApprovalRequest)
def reject_request(
    approval_id: str,
    payload: RejectDecisionRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_DECIDE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Record an explicit human rejection decision."""
    try:
        return service.reject(
            approval_id=approval_id,
            decision_by=current_user.user_id,
            reason=payload.reason,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/approvals/{approval_id}/cancel", response_model=ApprovalRequest)
def cancel_request(
    approval_id: str,
    payload: CancelApprovalRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_DECIDE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Cancel a pending approval request."""
    try:
        return service.cancel(
            approval_id=approval_id,
            actor=current_user.user_id,
            reason=payload.reason,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/approvals/{approval_id}/audit", response_model=List[ApprovalAuditEvent])
def get_approval_audit(
    approval_id: str,
    storage: ApprovalStorage = Depends(get_approval_storage),
) -> List[ApprovalAuditEvent]:
    """Retrieve append-only audit history for an approval request."""
    if storage.get_approval(approval_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval '{approval_id}' not found.",
        )
    return storage.get_audit_history(approval_id)


@router.get("/recommendations/{recommendation_id}/authorization", response_model=AuthorizationResult)
def check_recommendation_authorization(
    recommendation_id: str,
    service: ApprovalService = Depends(get_approval_service),
) -> AuthorizationResult:
    """Check whether a recommendation has valid human authorization."""
    return service.check_authorization(recommendation_id)


def get_execution_service(
    exec_storage: ExecutionStorage = Depends(get_execution_storage),
    rec_storage: RecommendationStorage = Depends(get_recommendation_storage),
    risk_storage: RiskStorage = Depends(get_risk_storage),
    approval_storage: ApprovalStorage = Depends(get_approval_storage),
    approval_service: ApprovalService = Depends(get_approval_service),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> ExecutionService:
    """FastAPI dependency provider for ExecutionService."""
    return ExecutionService(
        exec_storage=exec_storage,
        rec_storage=rec_storage,
        risk_storage=risk_storage,
        approval_storage=approval_storage,
        approval_service=approval_service,
        inventory_store=inventory_store,
    )


@router.post("/executions", response_model=ExecutionRequest, status_code=status.HTTP_201_CREATED)
def create_execution_request(
    payload: CreateExecutionRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.EXECUTIONS_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionRequest:
    """Queue a controlled or simulated remediation execution."""
    try:
        secured_payload = payload.model_copy(update={"requested_by": current_user.user_id})
        return service.create_execution(secured_payload)
    except ExecutionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get(
    "/executions",
    response_model=PaginatedResponse[ExecutionRequest],
    dependencies=[Depends(require_permissions(Permission.EXECUTIONS_READ))],
)
def list_executions(
    recommendation_id: Optional[str] = None,
    exec_status: Optional[ExecutionStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> PaginatedResponse[ExecutionRequest]:
    """List remediation executions with filtering and pagination."""
    items, has_more = storage.list_executions(
        recommendation_id=recommendation_id,
        status=exec_status.value if exec_status else None,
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


@router.get("/executions/{execution_id}", response_model=ExecutionRequest)
def get_execution(
    execution_id: str,
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> ExecutionRequest:
    """Retrieve execution request details."""
    req = storage.get_execution(execution_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution '{execution_id}' not found.",
        )
    return req


@router.post("/executions/{execution_id}/run", response_model=ExecutionResult)
def run_execution(
    execution_id: str,
    _: UserPublic = Depends(require_permissions(Permission.EXECUTIONS_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionResult:
    """Run preflight validation and execute through the selected adapter."""
    try:
        return service.run_execution(execution_id)
    except ExecutionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ExecutionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/executions/{execution_id}/cancel", response_model=ExecutionRequest)
def cancel_execution(
    execution_id: str,
    _: UserPublic = Depends(require_permissions(Permission.EXECUTIONS_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionRequest:
    """Cancel a queued execution."""
    try:
        return service.cancel_execution(execution_id)
    except ExecutionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ExecutionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/executions/{execution_id}/audit", response_model=List[ExecutionAuditEvent])
def get_execution_audit(
    execution_id: str,
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> List[ExecutionAuditEvent]:
    """Retrieve append-only audit history for an execution."""
    if storage.get_execution(execution_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution '{execution_id}' not found.",
        )
    return storage.get_audit_history(execution_id)


@router.get("/recommendations/{recommendation_id}/executions", response_model=PaginatedResponse[ExecutionRequest])
def get_recommendation_executions(
    recommendation_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> PaginatedResponse[ExecutionRequest]:
    """List executions associated with a recommendation."""
    items, has_more = storage.list_executions(
        recommendation_id=recommendation_id, limit=limit, offset=offset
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


def get_approval_service(
    approval_storage: ApprovalStorage = Depends(get_approval_storage),
    rec_storage: RecommendationStorage = Depends(get_recommendation_storage),
    risk_storage: RiskStorage = Depends(get_risk_storage),
) -> ApprovalService:
    """FastAPI dependency provider for ApprovalService."""
    return ApprovalService(
        approval_storage=approval_storage,
        rec_storage=rec_storage,
        risk_storage=risk_storage,
    )


@router.post("/approvals", response_model=ApprovalRequest, status_code=status.HTTP_201_CREATED)
def create_approval_request(
    payload: CreateApprovalRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_CREATE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Create a pending human approval request for a recommendation."""
    try:
        return service.create_approval(
            recommendation_id=payload.recommendation_id,
            requested_by=current_user.user_id,
            ttl_minutes=payload.ttl_minutes,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/approvals", response_model=PaginatedResponse[ApprovalRequest])
def list_approvals(
    recommendation_id: Optional[str] = None,
    apr_status: Optional[ApprovalStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: ApprovalStorage = Depends(get_approval_storage),
) -> PaginatedResponse[ApprovalRequest]:
    """List approval requests with filtering and pagination."""
    items, has_more = storage.list_approvals(
        recommendation_id=recommendation_id,
        status=apr_status.value if apr_status else None,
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


@router.get("/approvals/{approval_id}", response_model=ApprovalRequest)
def get_approval(
    approval_id: str,
    storage: ApprovalStorage = Depends(get_approval_storage),
) -> ApprovalRequest:
    """Retrieve an approval request by ID."""
    req = storage.get_approval(approval_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval '{approval_id}' not found.",
        )
    return req


@router.post("/approvals/{approval_id}/approve", response_model=ApprovalRequest)
def approve_request(
    approval_id: str,
    payload: ApproveDecisionRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_DECIDE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Record an explicit human approval decision."""
    try:
        return service.approve(
            approval_id=approval_id,
            decision_by=current_user.user_id,
            reason=payload.reason,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/approvals/{approval_id}/reject", response_model=ApprovalRequest)
def reject_request(
    approval_id: str,
    payload: RejectDecisionRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_DECIDE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Record an explicit human rejection decision."""
    try:
        return service.reject(
            approval_id=approval_id,
            decision_by=current_user.user_id,
            reason=payload.reason,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/approvals/{approval_id}/cancel", response_model=ApprovalRequest)
def cancel_request(
    approval_id: str,
    payload: CancelApprovalRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.APPROVALS_DECIDE)),
    service: ApprovalService = Depends(get_approval_service),
) -> ApprovalRequest:
    """Cancel a pending approval request."""
    try:
        return service.cancel(
            approval_id=approval_id,
            actor=current_user.user_id,
            reason=payload.reason,
        )
    except ApprovalNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ApprovalConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/approvals/{approval_id}/audit", response_model=List[ApprovalAuditEvent])
def get_approval_audit(
    approval_id: str,
    storage: ApprovalStorage = Depends(get_approval_storage),
) -> List[ApprovalAuditEvent]:
    """Retrieve append-only audit history for an approval request."""
    if storage.get_approval(approval_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Approval '{approval_id}' not found.",
        )
    return storage.get_audit_history(approval_id)


@router.get("/recommendations/{recommendation_id}/authorization", response_model=AuthorizationResult)
def check_recommendation_authorization(
    recommendation_id: str,
    service: ApprovalService = Depends(get_approval_service),
) -> AuthorizationResult:
    """Check whether a recommendation has valid human authorization."""
    return service.check_authorization(recommendation_id)


def get_execution_service(
    exec_storage: ExecutionStorage = Depends(get_execution_storage),
    rec_storage: RecommendationStorage = Depends(get_recommendation_storage),
    risk_storage: RiskStorage = Depends(get_risk_storage),
    approval_storage: ApprovalStorage = Depends(get_approval_storage),
    approval_service: ApprovalService = Depends(get_approval_service),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> ExecutionService:
    """FastAPI dependency provider for ExecutionService."""
    return ExecutionService(
        exec_storage=exec_storage,
        rec_storage=rec_storage,
        risk_storage=risk_storage,
        approval_storage=approval_storage,
        approval_service=approval_service,
        inventory_store=inventory_store,
    )


@router.post("/executions", response_model=ExecutionRequest, status_code=status.HTTP_201_CREATED)
def create_execution_request(
    payload: CreateExecutionRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.EXECUTIONS_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionRequest:
    """Queue a controlled or simulated remediation execution."""
    try:
        secured_payload = payload.model_copy(update={"requested_by": current_user.user_id})
        return service.create_execution(secured_payload)
    except ExecutionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get(
    "/executions",
    response_model=PaginatedResponse[ExecutionRequest],
    dependencies=[Depends(require_permissions(Permission.EXECUTIONS_READ))],
)
def list_executions(
    recommendation_id: Optional[str] = None,
    exec_status: Optional[ExecutionStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> PaginatedResponse[ExecutionRequest]:
    """List remediation executions with filtering and pagination."""
    items, has_more = storage.list_executions(
        recommendation_id=recommendation_id,
        status=exec_status.value if exec_status else None,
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


@router.get("/executions/{execution_id}", response_model=ExecutionRequest)
def get_execution(
    execution_id: str,
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> ExecutionRequest:
    """Retrieve execution request details."""
    req = storage.get_execution(execution_id)
    if req is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution '{execution_id}' not found.",
        )
    return req


@router.post("/executions/{execution_id}/run", response_model=ExecutionResult)
def run_execution(
    execution_id: str,
    _: UserPublic = Depends(require_permissions(Permission.EXECUTIONS_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionResult:
    """Run preflight validation and execute through the selected adapter."""
    try:
        return service.run_execution(execution_id)
    except ExecutionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ExecutionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/executions/{execution_id}/cancel", response_model=ExecutionRequest)
def cancel_execution(
    execution_id: str,
    _: UserPublic = Depends(require_permissions(Permission.EXECUTIONS_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> ExecutionRequest:
    """Cancel a queued execution."""
    try:
        return service.cancel_execution(execution_id)
    except ExecutionNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ExecutionConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/executions/{execution_id}/audit", response_model=List[ExecutionAuditEvent])
def get_execution_audit(
    execution_id: str,
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> List[ExecutionAuditEvent]:
    """Retrieve append-only audit history for an execution."""
    if storage.get_execution(execution_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Execution '{execution_id}' not found.",
        )
    return storage.get_audit_history(execution_id)


@router.get("/recommendations/{recommendation_id}/executions", response_model=PaginatedResponse[ExecutionRequest])
def get_recommendation_executions(
    recommendation_id: str,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: ExecutionStorage = Depends(get_execution_storage),
) -> PaginatedResponse[ExecutionRequest]:
    """List executions associated with a recommendation."""
    items, has_more = storage.list_executions(
        recommendation_id=recommendation_id, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=items,
        limit=limit,
        offset=offset,
        returned_count=len(items),
        has_more=has_more,
    )


def get_recovery_engine(
    recovery_storage: RecoveryStorage = Depends(get_recovery_storage),
    exec_storage: ExecutionStorage = Depends(get_execution_storage),
    rec_storage: RecommendationStorage = Depends(get_recommendation_storage),
    health_evaluator: RuntimeHealthEvaluator = Depends(get_health_evaluator),
) -> RecoveryVerificationEngine:
    """FastAPI dependency provider for RecoveryVerificationEngine."""
    return RecoveryVerificationEngine(
        recovery_storage=recovery_storage,
        exec_storage=exec_storage,
        rec_storage=rec_storage,
        health_evaluator=health_evaluator,
    )


@router.post(
    "/executions/{execution_id}/verify-recovery",
    response_model=RecoveryVerification,
    status_code=status.HTTP_201_CREATED,
)
def verify_execution_recovery(
    execution_id: str,
    engine: RecoveryVerificationEngine = Depends(get_recovery_engine),
) -> RecoveryVerification:
    """Verify service recovery after remediation execution using fresh telemetry."""
    try:
        return engine.verify_recovery(execution_id)
    except RecoveryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/executions/{execution_id}/recovery", response_model=RecoveryVerification)
def get_execution_recovery(
    execution_id: str,
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> RecoveryVerification:
    """Retrieve persisted recovery verification for an execution."""
    ver = storage.get_verification_by_execution(execution_id)
    if ver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recovery verification for execution '{execution_id}' not found.",
        )
    return ver


@router.get(
    "/recovery-verifications",
    response_model=PaginatedResponse[RecoveryVerification],
    dependencies=[Depends(require_permissions(Permission.RECOVERY_READ))],
)
def list_recovery_verifications(
    recommendation_id: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> PaginatedResponse[RecoveryVerification]:
    """List persisted recovery verifications."""
    items, has_more = storage.list_verifications(
        recommendation_id=recommendation_id, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=items, limit=limit, offset=offset, returned_count=len(items), has_more=has_more
    )


@router.get("/recovery-verifications/{verification_id}", response_model=RecoveryVerification)
def get_recovery_verification(
    verification_id: str,
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> RecoveryVerification:
    ver = storage.get_verification(verification_id)
    if ver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification '{verification_id}' not found.",
        )
    return ver


@router.post(
    "/executions/{execution_id}/rollback-recommendations",
    response_model=RollbackRecord,
    status_code=status.HTTP_201_CREATED,
)
def create_rollback_recommendation(
    execution_id: str,
    payload: CreateRollbackRequest,
    _: UserPublic = Depends(require_permissions(Permission.ROLLBACKS_MANAGE)),
    engine: RecoveryVerificationEngine = Depends(get_recovery_engine),
) -> RollbackRecord:
    """Create a rollback recommendation for an execution."""
    try:
        return engine.recommend_rollback(execution_id, payload.reason, payload.trigger)
    except RecoveryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get(
    "/rollbacks",
    response_model=PaginatedResponse[RollbackRecord],
    dependencies=[Depends(require_permissions(Permission.RECOVERY_READ))],
)
def list_rollbacks(
    recommendation_id: Optional[str] = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> PaginatedResponse[RollbackRecord]:
    items, has_more = storage.list_rollbacks(
        recommendation_id=recommendation_id, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=items, limit=limit, offset=offset, returned_count=len(items), has_more=has_more
    )


@router.get("/rollbacks/{rollback_id}", response_model=RollbackRecord)
def get_rollback(
    rollback_id: str,
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> RollbackRecord:
    rbk = storage.get_rollback(rollback_id)
    if rbk is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollback '{rollback_id}' not found.",
        )
    return rbk


@router.patch("/rollbacks/{rollback_id}/status", response_model=RollbackRecord)
def update_rollback_status(
    rollback_id: str,
    payload: UpdateRollbackStatusRequest,
    current_user: UserPublic = Depends(require_permissions(Permission.ROLLBACKS_MANAGE)),
    engine: RecoveryVerificationEngine = Depends(get_recovery_engine),
) -> RollbackRecord:
    try:
        return engine.update_rollback_status(
            rollback_id=rollback_id,
            new_status=payload.status,
            actor=current_user.user_id,
            reason=payload.reason,
            approval_id=payload.approval_id,
        )
    except RecoveryNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RecoveryConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/rollbacks/{rollback_id}/audit", response_model=List[RollbackAuditEvent])
def get_rollback_audit(
    rollback_id: str,
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> List[RollbackAuditEvent]:
    if storage.get_rollback(rollback_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Rollback '{rollback_id}' not found.",
        )
    return storage.get_rollback_audit(rollback_id)


@router.get("/recommendations/{recommendation_id}/recovery-summary", response_model=RecoverySummaryResponse)
def get_recommendation_recovery_summary(
    recommendation_id: str,
    storage: RecoveryStorage = Depends(get_recovery_storage),
) -> RecoverySummaryResponse:
    vers, _ = storage.list_verifications(recommendation_id=recommendation_id, limit=50)
    rbks, _ = storage.list_rollbacks(recommendation_id=recommendation_id, limit=50)
    return RecoverySummaryResponse(
        recommendation_id=recommendation_id,
        verifications=vers,
        rollbacks=rbks,
    )


