"""Unified telemetry query service for Phase 2, M4."""

from datetime import datetime
from typing import Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

from app.core.config import Settings
from app.core.database import InventoryStore
from app.telemetry.aggregation import AggregationType, MetricBucket, aggregate_metrics
from app.telemetry.dependency_correlator import RuntimeDependencyCorrelator
from app.telemetry.evidence import RuntimeDependencyRecord, RuntimeHealthEvaluation
from app.telemetry.models import LogRecord, MetricSample, SpanRecord, TraceRecord
from app.telemetry.storage import TelemetryStorage

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Consistent bounded pagination wrapper."""

    items: List[T] = Field(default_factory=list)
    limit: int
    offset: int
    returned_count: int
    has_more: bool


class MetricAggregationResponse(BaseModel):
    """Aggregated time-series metric response."""

    service_id: str
    metric_name: str
    aggregation: AggregationType
    interval_seconds: int
    unit: Optional[str] = None
    buckets: List[MetricBucket] = Field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


class TraceDetailResponse(BaseModel):
    """Detailed trace view with persisted spans."""

    trace: TraceRecord
    spans: List[SpanRecord] = Field(default_factory=list)
    failed_span_count: int = 0


class ServiceTelemetrySummaryResponse(BaseModel):
    """Consolidated telemetry summary for a single known service."""

    service_id: str
    name: str
    type: str
    health: Optional[RuntimeHealthEvaluation] = None
    recent_metrics: List[MetricSample] = Field(default_factory=list)
    recent_traces: List[TraceRecord] = Field(default_factory=list)
    recent_logs: List[LogRecord] = Field(default_factory=list)
    dependencies: List[RuntimeDependencyRecord] = Field(default_factory=list)
    last_telemetry_at: Optional[datetime] = None


class TelemetryQueryService:
    """Service layer for querying persisted telemetry."""

    def __init__(
        self,
        storage: TelemetryStorage,
        inventory_store: InventoryStore,
        settings: Settings,
    ) -> None:
        self.storage = storage
        self.inventory_store = inventory_store
        self.settings = settings

    def query_metrics(
        self,
        service_id: Optional[str] = None,
        metric_name: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> PaginatedResponse[MetricSample]:
        eff_limit = min(limit or self.settings.telemetry_query_limit, self.settings.telemetry_query_limit)
        items, has_more = self.storage.query_metrics(
            service_id=service_id,
            metric_name=metric_name,
            start_time=start_time,
            end_time=end_time,
            sort_order=sort_order,
            limit=eff_limit,
            offset=offset,
        )
        return PaginatedResponse(
            items=items,
            limit=eff_limit,
            offset=offset,
            returned_count=len(items),
            has_more=has_more,
        )

    def aggregate_metrics(
        self,
        service_id: str,
        metric_name: str,
        aggregation: AggregationType,
        interval_seconds: int,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> MetricAggregationResponse:
        samples, _ = self.storage.query_metrics(
            service_id=service_id,
            metric_name=metric_name,
            start_time=start_time,
            end_time=end_time,
            sort_order="asc",
            limit=self.settings.telemetry_query_limit,
            offset=0,
        )
        unit = samples[0].unit if samples else None
        buckets = aggregate_metrics(samples, aggregation, interval_seconds)
        return MetricAggregationResponse(
            service_id=service_id,
            metric_name=metric_name,
            aggregation=aggregation,
            interval_seconds=interval_seconds,
            unit=unit,
            buckets=buckets,
            start_time=start_time,
            end_time=end_time,
        )

    def query_traces(
        self,
        service_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        status: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> PaginatedResponse[TraceRecord]:
        eff_limit = min(limit or self.settings.telemetry_query_limit, self.settings.telemetry_query_limit)
        items, has_more = self.storage.query_traces(
            service_id=service_id,
            trace_id=trace_id,
            start_time=start_time,
            end_time=end_time,
            status=status,
            limit=eff_limit,
            offset=offset,
        )
        return PaginatedResponse(
            items=items,
            limit=eff_limit,
            offset=offset,
            returned_count=len(items),
            has_more=has_more,
        )

    def get_trace_detail(self, trace_id: str) -> Optional[TraceDetailResponse]:
        trace = self.storage.get_trace_by_id(trace_id)
        if trace is None:
            return None
        spans = self.storage.get_spans_by_trace(trace_id, limit=self.settings.telemetry_query_limit)
        failed = sum(1 for s in spans if s.status == "ERROR")
        return TraceDetailResponse(trace=trace, spans=spans, failed_span_count=failed)

    def query_logs(
        self,
        service_id: Optional[str] = None,
        severity: Optional[str] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search: Optional[str] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> PaginatedResponse[LogRecord]:
        eff_limit = min(limit or self.settings.telemetry_query_limit, self.settings.telemetry_query_limit)
        items, has_more = self.storage.query_logs(
            service_id=service_id,
            severity=severity,
            trace_id=trace_id,
            span_id=span_id,
            start_time=start_time,
            end_time=end_time,
            search=search,
            sort_order=sort_order,
            limit=eff_limit,
            offset=offset,
        )
        return PaginatedResponse(
            items=items,
            limit=eff_limit,
            offset=offset,
            returned_count=len(items),
            has_more=has_more,
        )

    def get_service_summary(self, service_id: str) -> Optional[ServiceTelemetrySummaryResponse]:
        svc = self.inventory_store.get_service(service_id)
        if svc is None:
            return None
        health = self.storage.get_runtime_health(service_id)
        metrics, _ = self.storage.query_metrics(service_id=service_id, limit=10)
        traces, _ = self.storage.query_traces(service_id=service_id, limit=10)
        logs, _ = self.storage.query_logs(service_id=service_id, limit=10)
        correlator = RuntimeDependencyCorrelator(self.storage, self.inventory_store)
        deps = [
            d
            for d in correlator.correlate()
            if d.source_service_id == service_id or d.target_service_id == service_id
        ]
        timestamps = [m.timestamp for m in metrics] + [l.timestamp for l in logs]
        last_ts = max(timestamps) if timestamps else None
        return ServiceTelemetrySummaryResponse(
            service_id=svc.id,
            name=svc.name,
            type=svc.type,
            health=health,
            recent_metrics=metrics,
            recent_traces=traces,
            recent_logs=logs,
            dependencies=deps,
            last_telemetry_at=last_ts,
        )
