"""Telemetry ingestion API endpoints (Chronyx JSON protocol)."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.auth import require_permissions
from app.auth.rbac import Permission
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.database import InventoryStore, get_inventory_store
from app.telemetry.aggregation import AggregationType
from app.telemetry.dependency_correlator import RuntimeDependencyCorrelator
from app.telemetry.evidence import RuntimeDependencyRecord, RuntimeHealthEvaluation
from app.telemetry.health_evaluator import RuntimeHealthEvaluator
from app.telemetry.ingestor import IngestionResponse, TelemetryIngestor
from app.telemetry.models import LogRecord, LogSeverity, MetricSample, SpanStatus, TraceRecord
from app.telemetry.query_service import (
    MetricAggregationResponse,
    PaginatedResponse,
    ServiceTelemetrySummaryResponse,
    TelemetryQueryService,
    TraceDetailResponse,
)
from app.telemetry.rules import HealthRules
from app.telemetry.storage import TelemetryStorage, get_telemetry_storage

router = APIRouter(
    prefix="/telemetry",
    tags=["telemetry"],
    dependencies=[Depends(require_permissions(Permission.TELEMETRY_READ))],
)


class MetricsIngestRequest(BaseModel):
    """Chronyx JSON payload for ingesting metric samples."""

    metrics: List[Dict[str, Any]] = Field(..., description="List of metric sample objects")


class TracesIngestRequest(BaseModel):
    """Chronyx JSON payload for ingesting distributed trace spans."""

    spans: List[Dict[str, Any]] = Field(..., description="List of span objects")


class LogsIngestRequest(BaseModel):
    """Chronyx JSON payload for ingesting structured logs."""

    logs: List[Dict[str, Any]] = Field(..., description="List of log objects")


def get_telemetry_ingestor(
    storage: TelemetryStorage = Depends(get_telemetry_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
    settings: Settings = Depends(get_settings),
) -> TelemetryIngestor:
    """FastAPI dependency provider for TelemetryIngestor."""
    return TelemetryIngestor(
        storage=storage,
        inventory_store=inventory_store,
        settings=settings,
    )


def _response_with_status(result: IngestionResponse) -> JSONResponse:
    if result.ingestion_status == "failed":
        code = status.HTTP_500_INTERNAL_SERVER_ERROR
    elif result.ingestion_status == "rejected":
        code = status.HTTP_422_UNPROCESSABLE_ENTITY
    elif result.ingestion_status == "partially_accepted":
        code = status.HTTP_207_MULTI_STATUS
    else:
        code = status.HTTP_200_OK
    return JSONResponse(status_code=code, content=result.model_dump(mode="json"))


@router.post(
    "/metrics",
    response_model=IngestionResponse,
    dependencies=[Depends(require_permissions(Permission.TELEMETRY_INGEST))],
)
def ingest_metrics(
    payload: MetricsIngestRequest,
    ingestor: TelemetryIngestor = Depends(get_telemetry_ingestor),
) -> JSONResponse:
    """Ingest a batch of Chronyx JSON metric samples."""
    return _response_with_status(ingestor.ingest_metrics(payload.metrics))


@router.post(
    "/traces",
    response_model=IngestionResponse,
    dependencies=[Depends(require_permissions(Permission.TELEMETRY_INGEST))],
)
def ingest_traces(
    payload: TracesIngestRequest,
    ingestor: TelemetryIngestor = Depends(get_telemetry_ingestor),
) -> JSONResponse:
    """Ingest a batch of Chronyx JSON distributed trace spans."""
    return _response_with_status(ingestor.ingest_spans(payload.spans))


@router.post(
    "/logs",
    response_model=IngestionResponse,
    dependencies=[Depends(require_permissions(Permission.TELEMETRY_INGEST))],
)
def ingest_logs(
    payload: LogsIngestRequest,
    ingestor: TelemetryIngestor = Depends(get_telemetry_ingestor),
) -> JSONResponse:
    """Ingest a batch of Chronyx JSON structured logs."""
    return _response_with_status(ingestor.ingest_logs(payload.logs))


def get_health_evaluator(
    storage: TelemetryStorage = Depends(get_telemetry_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
    settings: Settings = Depends(get_settings),
) -> RuntimeHealthEvaluator:
    """FastAPI dependency provider for RuntimeHealthEvaluator."""
    return RuntimeHealthEvaluator(
        storage=storage,
        inventory_store=inventory_store,
        rules=HealthRules.from_settings(settings),
    )


def get_dependency_correlator(
    storage: TelemetryStorage = Depends(get_telemetry_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
) -> RuntimeDependencyCorrelator:
    """FastAPI dependency provider for RuntimeDependencyCorrelator."""
    return RuntimeDependencyCorrelator(storage=storage, inventory_store=inventory_store)


@router.get("/health", response_model=List[RuntimeHealthEvaluation])
def get_all_runtime_health(
    inventory_store: InventoryStore = Depends(get_inventory_store),
    storage: TelemetryStorage = Depends(get_telemetry_storage),
) -> List[RuntimeHealthEvaluation]:
    """Return latest persisted runtime health for known inventory services."""
    results: List[RuntimeHealthEvaluation] = []
    for svc in inventory_store.get_services():
        cached = storage.get_runtime_health(svc.id)
        if cached is not None:
            results.append(cached)
        else:
            results.append(
                RuntimeHealthEvaluation(
                    service_id=svc.id,
                    status="UNKNOWN",
                    reason="No runtime health evaluation recorded yet.",
                )
            )
    return results


@router.get("/health/{service_id}", response_model=RuntimeHealthEvaluation)
def get_service_runtime_health(
    service_id: str,
    inventory_store: InventoryStore = Depends(get_inventory_store),
    storage: TelemetryStorage = Depends(get_telemetry_storage),
) -> RuntimeHealthEvaluation:
    """Return detailed runtime health for a specific inventory service."""
    if inventory_store.get_service(service_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_id}' not found in inventory.",
        )
    cached = storage.get_runtime_health(service_id)
    if cached is not None:
        return cached
    return RuntimeHealthEvaluation(
        service_id=service_id,
        status="UNKNOWN",
        reason="No runtime health evaluation recorded yet.",
    )


@router.post("/health/evaluate", response_model=List[RuntimeHealthEvaluation])
def trigger_health_evaluation(
    evaluator: RuntimeHealthEvaluator = Depends(get_health_evaluator),
) -> List[RuntimeHealthEvaluation]:
    """Trigger an explicit runtime health evaluation cycle."""
    return evaluator.evaluate_all()


@router.get("/dependencies", response_model=List[RuntimeDependencyRecord])
def get_runtime_dependencies(
    correlator: RuntimeDependencyCorrelator = Depends(get_dependency_correlator),
) -> List[RuntimeDependencyRecord]:
    """Return observed, declared-only, and unverified runtime dependencies."""
    return correlator.correlate()


@router.get("/dependencies/{service_id}", response_model=List[RuntimeDependencyRecord])
def get_service_runtime_dependencies(
    service_id: str,
    inventory_store: InventoryStore = Depends(get_inventory_store),
    correlator: RuntimeDependencyCorrelator = Depends(get_dependency_correlator),
) -> List[RuntimeDependencyRecord]:
    """Return runtime dependency relationships involving the specified service."""
    if inventory_store.get_service(service_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_id}' not found in inventory.",
        )
    all_deps = correlator.correlate()
    return [
        d
        for d in all_deps
        if d.source_service_id == service_id or d.target_service_id == service_id
    ]


def get_query_service(
    storage: TelemetryStorage = Depends(get_telemetry_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
    settings: Settings = Depends(get_settings),
) -> TelemetryQueryService:
    """FastAPI dependency provider for TelemetryQueryService."""
    return TelemetryQueryService(
        storage=storage,
        inventory_store=inventory_store,
        settings=settings,
    )


def _validate_time_range(start_time: Optional[datetime], end_time: Optional[datetime]) -> None:
    if start_time and end_time and start_time > end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_time must be earlier than or equal to end_time.",
        )


@router.get("/metrics", response_model=PaginatedResponse[MetricSample])
def query_metrics(
    service_id: Optional[str] = None,
    metric_name: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    sort_order: Literal["asc", "desc"] = "desc",
    limit: int = Query(default=100, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> PaginatedResponse[MetricSample]:
    """Query persisted metric samples with filtering and pagination."""
    _validate_time_range(start_time, end_time)
    return query_service.query_metrics(
        service_id=service_id,
        metric_name=metric_name,
        start_time=start_time,
        end_time=end_time,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )


@router.get("/metrics/aggregate", response_model=MetricAggregationResponse)
def aggregate_metrics_endpoint(
    service_id: str,
    metric_name: str,
    aggregation: AggregationType = "avg",
    interval: int = Query(default=60, ge=1, le=86400, description="Bucket interval in seconds"),
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> MetricAggregationResponse:
    """Aggregate metric samples into UTC-aligned time buckets."""
    _validate_time_range(start_time, end_time)
    return query_service.aggregate_metrics(
        service_id=service_id,
        metric_name=metric_name,
        aggregation=aggregation,
        interval_seconds=interval,
        start_time=start_time,
        end_time=end_time,
    )


@router.get("/traces", response_model=PaginatedResponse[TraceRecord])
def query_traces(
    service_id: Optional[str] = None,
    trace_id: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    trace_status: Optional[SpanStatus] = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> PaginatedResponse[TraceRecord]:
    """Query distributed trace summaries with filtering and pagination."""
    _validate_time_range(start_time, end_time)
    return query_service.query_traces(
        service_id=service_id,
        trace_id=trace_id,
        start_time=start_time,
        end_time=end_time,
        status=trace_status,
        limit=limit,
        offset=offset,
    )


@router.get("/traces/{trace_id}", response_model=TraceDetailResponse)
def get_trace_detail(
    trace_id: str,
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> TraceDetailResponse:
    """Return trace metadata and all persisted spans for a trace_id."""
    detail = query_service.get_trace_detail(trace_id)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trace '{trace_id}' not found.",
        )
    return detail


@router.get("/traces/{trace_id}/logs", response_model=PaginatedResponse[LogRecord])
def get_trace_logs(
    trace_id: str,
    span_id: Optional[str] = None,
    limit: int = Query(default=100, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> PaginatedResponse[LogRecord]:
    """Retrieve structured logs correlated with a trace_id."""
    return query_service.query_logs(
        trace_id=trace_id,
        span_id=span_id,
        sort_order="asc",
        limit=limit,
        offset=offset,
    )


@router.get("/logs", response_model=PaginatedResponse[LogRecord])
def query_logs(
    service_id: Optional[str] = None,
    severity: Optional[LogSeverity] = None,
    trace_id: Optional[str] = None,
    span_id: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    search: Optional[str] = Query(default=None, max_length=200),
    sort_order: Literal["asc", "desc"] = "desc",
    limit: int = Query(default=100, ge=1, le=5000),
    offset: int = Query(default=0, ge=0),
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> PaginatedResponse[LogRecord]:
    """Query structured logs with filtering, bounded search, and pagination."""
    _validate_time_range(start_time, end_time)
    return query_service.query_logs(
        service_id=service_id,
        severity=severity,
        trace_id=trace_id,
        span_id=span_id,
        start_time=start_time,
        end_time=end_time,
        search=search,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )


@router.get("/services/{service_id}/summary", response_model=ServiceTelemetrySummaryResponse)
def get_service_telemetry_summary(
    service_id: str,
    query_service: TelemetryQueryService = Depends(get_query_service),
) -> ServiceTelemetrySummaryResponse:
    """Return consolidated telemetry summary for a known service."""
    summary = query_service.get_service_summary(service_id)
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_id}' not found in inventory.",
        )
    return summary
