"""Telemetry ingestion service for Chronyx-specific JSON payloads."""

from datetime import datetime, timezone
import re
import sqlite3
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, ValidationError

from app.core.config import Settings
from app.core.database import InventoryStore
from app.telemetry.models import LogRecord, MetricSample, SpanRecord, TraceRecord
from app.telemetry.storage import TelemetryStorage

IngestionStatus = Literal["accepted", "partially_accepted", "rejected", "failed"]

_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.\-:]+$")


class IngestionErrorItem(BaseModel):
    """Record-level ingestion error detail."""

    index: int
    category: str
    field: str
    message: str


class IngestionResponse(BaseModel):
    """Structured response returned by telemetry ingestion endpoints."""

    accepted_count: int = 0
    rejected_count: int = 0
    duplicate_count: int = 0
    ingestion_status: IngestionStatus
    errors: List[IngestionErrorItem] = Field(default_factory=list)
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TelemetryIngestor:
    """Validates, normalizes, and persists metrics, spans, and logs."""

    def __init__(
        self,
        storage: TelemetryStorage,
        inventory_store: InventoryStore,
        settings: Settings,
    ) -> None:
        self.storage = storage
        self.inventory_store = inventory_store
        self.settings = settings

    def _resolve_service_id(
        self, raw_record: Dict[str, Any], index: int, errors: List[IngestionErrorItem]
    ) -> Optional[str]:
        service_id = raw_record.get("service_id")
        if not isinstance(service_id, str) or not service_id.strip():
            errors.append(
                IngestionErrorItem(
                    index=index,
                    category="validation_error",
                    field="service_id",
                    message="service_id is required and must be a non-empty string.",
                )
            )
            return None

        cleaned = service_id.strip()
        try:
            if self.inventory_store.count() == 0:
                errors.append(
                    IngestionErrorItem(
                        index=index,
                        category="inventory_unavailable",
                        field="service_id",
                        message="Service inventory is empty; cannot validate service_id.",
                    )
                )
                return None
            service = self.inventory_store.get_service(cleaned)
        except Exception as exc:
            errors.append(
                IngestionErrorItem(
                    index=index,
                    category="inventory_lookup_failure",
                    field="service_id",
                    message=f"Inventory lookup failed: {exc}",
                )
            )
            return None

        if service is None:
            errors.append(
                IngestionErrorItem(
                    index=index,
                    category="unknown_service",
                    field="service_id",
                    message=f"Service '{cleaned}' is not registered in the discovered inventory.",
                )
            )
            return None

        return cleaned

    def _validate_attributes(
        self, attrs: Any, index: int, field: str, errors: List[IngestionErrorItem]
    ) -> bool:
        if attrs is None:
            return True
        if not isinstance(attrs, dict):
            errors.append(
                IngestionErrorItem(
                    index=index,
                    category="validation_error",
                    field=field,
                    message=f"{field} must be a JSON object.",
                )
            )
            return False
        if len(attrs) > self.settings.telemetry_max_attributes:
            errors.append(
                IngestionErrorItem(
                    index=index,
                    category="limit_exceeded",
                    field=field,
                    message=f"{field} exceeds maximum of {self.settings.telemetry_max_attributes} keys.",
                )
            )
            return False
        return True

    def ingest_metrics(self, records: List[Dict[str, Any]]) -> IngestionResponse:
        """Validate, normalize, and persist a batch of metric samples."""
        if len(records) > self.settings.telemetry_max_batch_size:
            return IngestionResponse(
                rejected_count=len(records),
                ingestion_status="rejected",
                errors=[
                    IngestionErrorItem(
                        index=0,
                        category="batch_limit_exceeded",
                        field="metrics",
                        message=f"Batch size {len(records)} exceeds max {self.settings.telemetry_max_batch_size}.",
                    )
                ],
            )

        errors: List[IngestionErrorItem] = []
        valid_samples: List[MetricSample] = []
        duplicate_count = 0

        for idx, raw in enumerate(records):
            if not isinstance(raw, dict):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="record",
                        message="Metric record must be a JSON object.",
                    )
                )
                continue

            if not self._resolve_service_id(raw, idx, errors):
                continue

            if not self._validate_attributes(
                raw.get("resource_attributes"), idx, "resource_attributes", errors
            ) or not self._validate_attributes(
                raw.get("metric_attributes"), idx, "metric_attributes", errors
            ):
                continue

            try:
                sample = MetricSample.model_validate(raw)
            except ValidationError as exc:
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="metric",
                        message=str(exc.errors()[0]["msg"]) if exc.errors() else str(exc),
                    )
                )
                continue

            if sample.unit in {"%", "percent"} and not (0.0 <= sample.metric_value <= 100.0):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="range_error",
                        field="metric_value",
                        message="Percentage utilization must be between 0.0 and 100.0.",
                    )
                )
                continue

            try:
                if self.storage.record_exists("metric_samples", "id", sample.id):
                    duplicate_count += 1
                    continue
            except sqlite3.Error:
                return IngestionResponse(
                    rejected_count=len(records),
                    ingestion_status="failed",
                    errors=[
                        IngestionErrorItem(
                            index=idx,
                            category="storage_error",
                            field="database",
                            message="Failed to query telemetry storage.",
                        )
                    ],
                )

            valid_samples.append(sample)

        accepted_count = 0
        if valid_samples:
            try:
                accepted_count = self.storage.store_metric_samples(valid_samples)
            except sqlite3.Error:
                return IngestionResponse(
                    rejected_count=len(records),
                    ingestion_status="failed",
                    errors=[
                        IngestionErrorItem(
                            index=0,
                            category="storage_error",
                            field="database",
                            message="Failed to persist metric samples.",
                        )
                    ],
                )

        rejected_count = len(errors)
        status: IngestionStatus
        if rejected_count == 0:
            status = "accepted"
        elif accepted_count > 0 or duplicate_count > 0:
            status = "partially_accepted"
        else:
            status = "rejected"

        return IngestionResponse(
            accepted_count=accepted_count,
            rejected_count=rejected_count,
            duplicate_count=duplicate_count,
            ingestion_status=status,
            errors=errors,
        )

    def ingest_spans(self, records: List[Dict[str, Any]]) -> IngestionResponse:
        """Validate, normalize, and persist a batch of distributed trace spans."""
        if len(records) > self.settings.telemetry_max_batch_size:
            return IngestionResponse(
                rejected_count=len(records),
                ingestion_status="rejected",
                errors=[
                    IngestionErrorItem(
                        index=0,
                        category="batch_limit_exceeded",
                        field="spans",
                        message=f"Batch size {len(records)} exceeds max {self.settings.telemetry_max_batch_size}.",
                    )
                ],
            )

        errors: List[IngestionErrorItem] = []
        valid_spans: List[SpanRecord] = []
        duplicate_count = 0

        for idx, raw in enumerate(records):
            if not isinstance(raw, dict):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="record",
                        message="Span record must be a JSON object.",
                    )
                )
                continue

            if not self._resolve_service_id(raw, idx, errors):
                continue

            if not self._validate_attributes(raw.get("attributes"), idx, "attributes", errors):
                continue

            op_name = raw.get("operation_name")
            if isinstance(op_name, str) and len(op_name) > self.settings.telemetry_max_operation_length:
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="limit_exceeded",
                        field="operation_name",
                        message=f"operation_name exceeds {self.settings.telemetry_max_operation_length} characters.",
                    )
                )
                continue

            try:
                span = SpanRecord.model_validate(raw)
            except ValidationError as exc:
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="span",
                        message=str(exc.errors()[0]["msg"]) if exc.errors() else str(exc),
                    )
                )
                continue

            if not _ID_PATTERN.match(span.trace_id) or not _ID_PATTERN.match(span.span_id):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="trace_id",
                        message="trace_id and span_id must contain only alphanumeric, '-', '_', '.', or ':' characters.",
                    )
                )
                continue

            if span.parent_span_id and not _ID_PATTERN.match(span.parent_span_id):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="parent_span_id",
                        message="parent_span_id contains invalid characters.",
                    )
                )
                continue

            expected_ms = (span.end_time - span.start_time).total_seconds() * 1000.0
            if abs(span.duration_ms - expected_ms) > 5.0:
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="duration_ms",
                        message="duration_ms does not match end_time - start_time.",
                    )
                )
                continue

            try:
                if self.storage.span_exists(span.trace_id, span.span_id):
                    duplicate_count += 1
                    continue
            except sqlite3.Error:
                return IngestionResponse(
                    rejected_count=len(records),
                    ingestion_status="failed",
                    errors=[
                        IngestionErrorItem(
                            index=idx,
                            category="storage_error",
                            field="database",
                            message="Failed to query telemetry storage.",
                        )
                    ],
                )

            valid_spans.append(span)

        accepted_count = 0
        if valid_spans:
            try:
                accepted_count = self.storage.store_spans(valid_spans)
                # Build/update TraceRecord summaries per trace_id
                by_trace: Dict[str, List[SpanRecord]] = {}
                for sp in valid_spans:
                    by_trace.setdefault(sp.trace_id, []).append(sp)
                traces = [
                    TraceRecord(
                        trace_id=tid,
                        root_service_id=next(
                            (s.service_id for s in sps if s.parent_span_id is None), None
                        ),
                        start_time=min(s.start_time for s in sps),
                        end_time=max(s.end_time for s in sps),
                        duration_ms=(
                            max(s.end_time for s in sps) - min(s.start_time for s in sps)
                        ).total_seconds()
                        * 1000.0,
                        status="ERROR" if any(s.status == "ERROR" for s in sps) else "OK",
                        span_count=len(sps),
                    )
                    for tid, sps in by_trace.items()
                ]
                self.storage.store_traces(traces)
            except sqlite3.Error:
                return IngestionResponse(
                    rejected_count=len(records),
                    ingestion_status="failed",
                    errors=[
                        IngestionErrorItem(
                            index=0,
                            category="storage_error",
                            field="database",
                            message="Failed to persist span/trace records.",
                        )
                    ],
                )

        rejected_count = len(errors)
        status: IngestionStatus
        if rejected_count == 0:
            status = "accepted"
        elif accepted_count > 0 or duplicate_count > 0:
            status = "partially_accepted"
        else:
            status = "rejected"

        return IngestionResponse(
            accepted_count=accepted_count,
            rejected_count=rejected_count,
            duplicate_count=duplicate_count,
            ingestion_status=status,
            errors=errors,
        )

    def ingest_logs(self, records: List[Dict[str, Any]]) -> IngestionResponse:
        """Validate, normalize, and persist a batch of structured logs."""
        if len(records) > self.settings.telemetry_max_batch_size:
            return IngestionResponse(
                rejected_count=len(records),
                ingestion_status="rejected",
                errors=[
                    IngestionErrorItem(
                        index=0,
                        category="batch_limit_exceeded",
                        field="logs",
                        message=f"Batch size {len(records)} exceeds max {self.settings.telemetry_max_batch_size}.",
                    )
                ],
            )

        errors: List[IngestionErrorItem] = []
        valid_logs: List[LogRecord] = []
        duplicate_count = 0

        for idx, raw in enumerate(records):
            if not isinstance(raw, dict):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="record",
                        message="Log record must be a JSON object.",
                    )
                )
                continue

            if not self._resolve_service_id(raw, idx, errors):
                continue

            if not self._validate_attributes(raw.get("attributes"), idx, "attributes", errors):
                continue

            msg = raw.get("message")
            if isinstance(msg, str) and len(msg) > self.settings.telemetry_max_message_length:
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="limit_exceeded",
                        field="message",
                        message=f"message exceeds {self.settings.telemetry_max_message_length} characters.",
                    )
                )
                continue

            try:
                log_entry = LogRecord.model_validate(raw)
            except ValidationError as exc:
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="log",
                        message=str(exc.errors()[0]["msg"]) if exc.errors() else str(exc),
                    )
                )
                continue

            if log_entry.trace_id and not _ID_PATTERN.match(log_entry.trace_id):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="trace_id",
                        message="trace_id contains invalid characters.",
                    )
                )
                continue

            if log_entry.span_id and not _ID_PATTERN.match(log_entry.span_id):
                errors.append(
                    IngestionErrorItem(
                        index=idx,
                        category="validation_error",
                        field="span_id",
                        message="span_id contains invalid characters.",
                    )
                )
                continue

            try:
                if self.storage.record_exists("logs", "id", log_entry.id):
                    duplicate_count += 1
                    continue
            except sqlite3.Error:
                return IngestionResponse(
                    rejected_count=len(records),
                    ingestion_status="failed",
                    errors=[
                        IngestionErrorItem(
                            index=idx,
                            category="storage_error",
                            field="database",
                            message="Failed to query telemetry storage.",
                        )
                    ],
                )

            valid_logs.append(log_entry)

        accepted_count = 0
        if valid_logs:
            try:
                accepted_count = self.storage.store_logs(valid_logs)
            except sqlite3.Error:
                return IngestionResponse(
                    rejected_count=len(records),
                    ingestion_status="failed",
                    errors=[
                        IngestionErrorItem(
                            index=0,
                            category="storage_error",
                            field="database",
                            message="Failed to persist log records.",
                        )
                    ],
                )

        rejected_count = len(errors)
        status: IngestionStatus
        if rejected_count == 0:
            status = "accepted"
        elif accepted_count > 0 or duplicate_count > 0:
            status = "partially_accepted"
        else:
            status = "rejected"

        return IngestionResponse(
            accepted_count=accepted_count,
            rejected_count=rejected_count,
            duplicate_count=duplicate_count,
            ingestion_status=status,
            errors=errors,
        )
