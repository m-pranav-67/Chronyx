"""RCA visualization and investigation API endpoints."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.auth import require_permissions
from app.auth.rbac import Permission
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.database import InventoryStore, get_inventory_store
from app.graph.builder import build_dependency_graph
from app.incidents.service import IncidentNotFoundError, IncidentService
from app.incidents.storage import IncidentStorage, get_incident_storage
from app.rca.candidates import PropagationPath, RCACandidate
from app.rca.engine import RCAEngine
from app.rca.evidence_correlator import EvidenceCorrelator
from app.rca.investigation_models import InvestigationRecord, InvestigationStatus
from app.rca.investigation_storage import InvestigationStorage, get_investigation_storage
from app.rca.models import EvidenceCollection
from app.rca.orchestrator import RCAOrchestrator
from app.telemetry.query_service import PaginatedResponse
from app.telemetry.storage import TelemetryStorage, get_telemetry_storage

router = APIRouter(
    prefix="/rca",
    tags=["rca"],
    dependencies=[Depends(require_permissions(Permission.RCA_READ))],
)


class InvestigateRequest(BaseModel):
    """Request payload to start an RCA investigation."""

    incident_id: str


class InvestigateResponse(BaseModel):
    """Response returned after starting/completing an RCA investigation."""

    investigation_id: str
    incident_id: str
    status: InvestigationStatus
    current_stage: Optional[str] = None
    started_at: datetime


class RCAGraphResponse(BaseModel):
    """RCA-annotated dependency graph response."""

    investigation_id: str
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]
    primary_root_cause: Optional[RCACandidate] = None
    affected_services: List[str]
    propagation_paths: List[PropagationPath]


class RCATimelineEvent(BaseModel):
    """Chronological event in an RCA investigation timeline."""

    timestamp: datetime
    event_type: str
    description: str
    source_ref: str
    service_id: Optional[str] = None


def get_rca_orchestrator(
    telemetry_storage: TelemetryStorage = Depends(get_telemetry_storage),
    incident_storage: IncidentStorage = Depends(get_incident_storage),
    investigation_storage: InvestigationStorage = Depends(get_investigation_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
    settings: Settings = Depends(get_settings),
) -> RCAOrchestrator:
    """FastAPI dependency provider for RCAOrchestrator."""
    return RCAOrchestrator(
        incident_service=IncidentService(incident_storage, inventory_store),
        evidence_correlator=EvidenceCorrelator(
            telemetry_storage, incident_storage, inventory_store, settings
        ),
        rca_engine=RCAEngine(inventory_store),
        investigation_storage=investigation_storage,
    )


@router.get("/health")
def get_rca_health(
    investigation_storage: InvestigationStorage = Depends(get_investigation_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> Dict[str, Any]:
    """Verify RCA subsystem availability."""
    storage_ok = True
    try:
        investigation_storage.list_investigations(limit=1)
    except Exception:
        storage_ok = False

    return {
        "status": "ok" if storage_ok else "degraded",
        "components": {
            "investigation_storage": "ok" if storage_ok else "error",
            "rca_engine": "ok",
            "evidence_correlator": "ok",
            "orchestrator": "ok",
            "inventory_services": inventory_store.count(),
        },
    }


@router.post(
    "/investigate",
    response_model=InvestigateResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_permissions(Permission.RCA_INVESTIGATE))],
)
def start_investigation(
    payload: InvestigateRequest,
    orchestrator: RCAOrchestrator = Depends(get_rca_orchestrator),
) -> InvestigateResponse:
    """Run an agentic RCA investigation for an existing incident."""
    try:
        record = orchestrator.run_investigation(payload.incident_id)
    except IncidentNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return InvestigateResponse(
        investigation_id=record.investigation_id,
        incident_id=record.incident_id,
        status=record.status,
        current_stage=record.current_stage,
        started_at=record.started_at,
    )


@router.get("/investigations", response_model=PaginatedResponse[InvestigationRecord])
def list_investigations(
    incident_id: Optional[str] = None,
    inv_status: Optional[InvestigationStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    storage: InvestigationStorage = Depends(get_investigation_storage),
) -> PaginatedResponse[InvestigationRecord]:
    """List persisted RCA investigations with filtering and pagination."""
    items, has_more = storage.list_investigations(
        incident_id=incident_id, status=inv_status, limit=limit, offset=offset
    )
    return PaginatedResponse(
        items=items,
        limit=limit,
        offset=offset,
        returned_count=len(items),
        has_more=has_more,
    )


@router.get("/investigations/{investigation_id}", response_model=InvestigationRecord)
def get_investigation(
    investigation_id: str,
    storage: InvestigationStorage = Depends(get_investigation_storage),
) -> InvestigationRecord:
    """Retrieve a persisted RCA investigation by ID."""
    record = storage.get_investigation(investigation_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    return record


@router.get("/investigations/{investigation_id}/evidence", response_model=EvidenceCollection)
def get_investigation_evidence(
    investigation_id: str,
    storage: InvestigationStorage = Depends(get_investigation_storage),
    incident_storage: IncidentStorage = Depends(get_incident_storage),
    telemetry_storage: TelemetryStorage = Depends(get_telemetry_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
    settings: Settings = Depends(get_settings),
) -> EvidenceCollection:
    """Retrieve correlated evidence for an investigation."""
    record = storage.get_investigation(investigation_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    incident = incident_storage.get_incident(record.incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{record.incident_id}' not found.",
        )
    correlator = EvidenceCorrelator(
        telemetry_storage, incident_storage, inventory_store, settings
    )
    return correlator.correlate(incident)


@router.get("/investigations/{investigation_id}/graph", response_model=RCAGraphResponse)
def get_investigation_graph(
    investigation_id: str,
    storage: InvestigationStorage = Depends(get_investigation_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> RCAGraphResponse:
    """Return the dependency graph annotated with RCA candidates and propagation paths."""
    record = storage.get_investigation(investigation_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    services = inventory_store.get_services()
    graph_result = build_dependency_graph(services)
    rca = record.rca_result
    primary_id = rca.primary_root_cause.service_id if rca and rca.primary_root_cause else None
    affected = set(rca.affected_services) if rca else set()

    nodes = [
        {
            "id": nid,
            "name": attrs.get("name", nid),
            "type": attrs.get("type", "service"),
            "role": (
                "root_cause"
                if nid == primary_id
                else "affected"
                if nid in affected
                else "normal"
            ),
        }
        for nid, attrs in graph_result.graph.nodes(data=True)
    ]
    edges = [
        {"source": src, "target": tgt, "type": attrs.get("type", "depends_on")}
        for src, tgt, attrs in graph_result.graph.edges(data=True)
    ]
    return RCAGraphResponse(
        investigation_id=investigation_id,
        nodes=nodes,
        edges=edges,
        primary_root_cause=rca.primary_root_cause if rca else None,
        affected_services=list(affected),
        propagation_paths=rca.probable_propagation_path if rca else [],
    )


@router.get("/investigations/{investigation_id}/timeline", response_model=List[RCATimelineEvent])
def get_investigation_timeline(
    investigation_id: str,
    storage: InvestigationStorage = Depends(get_investigation_storage),
    incident_storage: IncidentStorage = Depends(get_incident_storage),
) -> List[RCATimelineEvent]:
    """Return chronological events from the incident and investigation stages."""
    record = storage.get_investigation(investigation_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    events: List[RCATimelineEvent] = []
    for inc_evt in incident_storage.get_timeline(record.incident_id):
        events.append(
            RCATimelineEvent(
                timestamp=inc_evt.timestamp,
                event_type=inc_evt.event_type,
                description=inc_evt.description,
                source_ref=inc_evt.source_ref,
                service_id=inc_evt.service_id,
            )
        )
    for st in record.stages:
        if st.started_at:
            events.append(
                RCATimelineEvent(
                    timestamp=st.started_at,
                    event_type=f"stage_{st.status.lower()}",
                    description=f"Stage '{st.stage_name}' {st.status}",
                    source_ref=f"investigation:{record.investigation_id}:{st.stage_name}",
                )
            )
    events.sort(key=lambda e: e.timestamp)
    return events
