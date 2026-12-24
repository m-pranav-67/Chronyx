"""Incident detection and management API endpoints."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.auth import require_permissions
from app.auth.rbac import Permission

from app.api.telemetry import get_health_evaluator
from app.core.database import InventoryStore, get_inventory_store
from app.incidents.detector import IncidentDetector
from app.incidents.models import (
    Incident,
    IncidentCreateRequest,
    IncidentSeverity,
    IncidentStatus,
    IncidentTimelineEvent,
    IncidentUpdateRequest,
)
from app.incidents.service import (
    IncidentNotFoundError,
    IncidentService,
    InvalidIncidentOperationError,
)
from app.incidents.storage import IncidentStorage, get_incident_storage
from app.telemetry.health_evaluator import RuntimeHealthEvaluator
from app.telemetry.query_service import PaginatedResponse

router = APIRouter(
    prefix="/incidents",
    tags=["incidents"],
    dependencies=[Depends(require_permissions(Permission.INCIDENTS_READ))],
)


def get_incident_service(
    storage: IncidentStorage = Depends(get_incident_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> IncidentService:
    """FastAPI dependency provider for IncidentService."""
    return IncidentService(storage=storage, inventory_store=inventory_store)


def get_incident_detector(
    storage: IncidentStorage = Depends(get_incident_storage),
    health_evaluator: RuntimeHealthEvaluator = Depends(get_health_evaluator),
) -> IncidentDetector:
    """FastAPI dependency provider for IncidentDetector."""
    return IncidentDetector(incident_storage=storage, health_evaluator=health_evaluator)


@router.post(
    "",
    response_model=Incident,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permissions(Permission.INCIDENTS_MANAGE))],
)
def create_incident(
    payload: IncidentCreateRequest,
    service: IncidentService = Depends(get_incident_service),
) -> Incident:
    """Create a new incident for known inventory services."""
    try:
        return service.create_incident(payload)
    except InvalidIncidentOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.get("", response_model=PaginatedResponse[Incident])
def list_incidents(
    incident_status: Optional[IncidentStatus] = Query(default=None, alias="status"),
    severity: Optional[IncidentSeverity] = None,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    service: IncidentService = Depends(get_incident_service),
) -> PaginatedResponse[Incident]:
    """List incidents with optional status/severity filtering and pagination."""
    items, has_more = service.list_incidents(
        status=incident_status, severity=severity, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=items,
        limit=limit,
        offset=offset,
        returned_count=len(items),
        has_more=has_more,
    )


@router.post(
    "/detect",
    response_model=List[Incident],
    dependencies=[Depends(require_permissions(Permission.INCIDENTS_MANAGE))],
)
def detect_incidents(
    detector: IncidentDetector = Depends(get_incident_detector),
) -> List[Incident]:
    """Run deterministic incident detection against current runtime health."""
    return detector.detect()


@router.get("/{incident_id}", response_model=Incident)
def get_incident(
    incident_id: str,
    service: IncidentService = Depends(get_incident_service),
) -> Incident:
    """Retrieve a single incident by ID."""
    try:
        return service.get_incident(incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{incident_id}",
    response_model=Incident,
    dependencies=[Depends(require_permissions(Permission.INCIDENTS_MANAGE))],
)
def update_incident(
    incident_id: str,
    payload: IncidentUpdateRequest,
    service: IncidentService = Depends(get_incident_service),
) -> Incident:
    """Update incident fields and status with transition validation."""
    try:
        return service.update_incident(incident_id, payload)
    except IncidentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except InvalidIncidentOperationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc


@router.get("/{incident_id}/timeline", response_model=List[IncidentTimelineEvent])
def get_incident_timeline(
    incident_id: str,
    service: IncidentService = Depends(get_incident_service),
) -> List[IncidentTimelineEvent]:
    """Retrieve chronological timeline events for an incident."""
    try:
        return service.get_timeline(incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
