"""Pydantic v2 telemetry data models with strict UTC-aware validation."""

from datetime import datetime, timezone
import math
from typing import Any, Dict, Literal, Optional
import uuid

from pydantic import BaseModel, Field, field_validator, model_validator


RuntimeHealthState = Literal["UNKNOWN", "HEALTHY", "DEGRADED", "UNAVAILABLE"]
SpanStatus = Literal["UNSET", "OK", "ERROR"]
LogSeverity = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


def _ensure_utc_datetime(value: datetime) -> datetime:
    """Require timezone-aware datetime and normalize to UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Timestamp must be timezone-aware (UTC).")
    return value.astimezone(timezone.utc)


def _require_non_empty(value: str, field_name: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{field_name} must not be empty or whitespace.")
    return cleaned


class MetricSample(BaseModel):
    """Single observed runtime metric sample."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    service_id: str = Field(..., min_length=1)
    metric_name: str = Field(..., min_length=1)
    metric_value: float
    unit: str = Field(default="1", min_length=1)
    timestamp: datetime
    source: str = Field(default="otlp", min_length=1)
    resource_attributes: Dict[str, Any] = Field(default_factory=dict)
    metric_attributes: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("id", "service_id", "metric_name", "unit", "source")
    @classmethod
    def validate_strings(cls, value: str, info: Any) -> str:
        return _require_non_empty(value, info.field_name)

    @field_validator("metric_value")
    @classmethod
    def validate_finite_value(cls, value: float) -> float:
        if not math.isfinite(value):
            raise ValueError("metric_value must be a finite number.")
        return value

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, value: datetime) -> datetime:
        return _ensure_utc_datetime(value)


class SpanRecord(BaseModel):
    """Single distributed trace span."""

    trace_id: str = Field(..., min_length=1)
    span_id: str = Field(..., min_length=1)
    parent_span_id: Optional[str] = None
    service_id: str = Field(..., min_length=1)
    operation_name: str = Field(..., min_length=1)
    start_time: datetime
    end_time: datetime
    duration_ms: float = Field(..., ge=0.0)
    status: SpanStatus = "UNSET"
    span_kind: str = Field(default="INTERNAL", min_length=1)
    attributes: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("trace_id", "span_id", "service_id", "operation_name", "span_kind")
    @classmethod
    def validate_strings(cls, value: str, info: Any) -> str:
        return _require_non_empty(value, info.field_name)

    @field_validator("parent_span_id")
    @classmethod
    def validate_parent_span(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        return _require_non_empty(value, "parent_span_id")

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_timestamps(cls, value: datetime) -> datetime:
        return _ensure_utc_datetime(value)

    @model_validator(mode="after")
    def validate_time_order(self) -> "SpanRecord":
        if self.end_time < self.start_time:
            raise ValueError("end_time must be greater than or equal to start_time.")
        if self.parent_span_id == self.span_id:
            raise ValueError("parent_span_id cannot equal span_id.")
        return self


class TraceRecord(BaseModel):
    """Aggregated distributed trace summary."""

    trace_id: str = Field(..., min_length=1)
    root_service_id: Optional[str] = None
    start_time: datetime
    end_time: datetime
    duration_ms: float = Field(..., ge=0.0)
    status: SpanStatus = "UNSET"
    span_count: int = Field(default=1, ge=1)

    @field_validator("trace_id")
    @classmethod
    def validate_trace_id(cls, value: str) -> str:
        return _require_non_empty(value, "trace_id")

    @field_validator("start_time", "end_time")
    @classmethod
    def validate_timestamps(cls, value: datetime) -> datetime:
        return _ensure_utc_datetime(value)

    @model_validator(mode="after")
    def validate_time_order(self) -> "TraceRecord":
        if self.end_time < self.start_time:
            raise ValueError("end_time must be greater than or equal to start_time.")
        return self


class LogRecord(BaseModel):
    """Structured log entry with optional trace/span correlation."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    service_id: str = Field(..., min_length=1)
    timestamp: datetime
    severity: LogSeverity = "INFO"
    message: str = Field(..., min_length=1)
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("id", "service_id", "message")
    @classmethod
    def validate_strings(cls, value: str, info: Any) -> str:
        return _require_non_empty(value, info.field_name)

    @field_validator("timestamp")
    @classmethod
    def validate_timestamp(cls, value: datetime) -> datetime:
        return _ensure_utc_datetime(value)


class RuntimeServiceStatus(BaseModel):
    """Observed runtime status for a service (defaults to UNKNOWN)."""

    service_id: str = Field(..., min_length=1)
    status: RuntimeHealthState = "UNKNOWN"
    last_observed_at: Optional[datetime] = None
    last_telemetry_at: Optional[datetime] = None
    observation_source: Optional[str] = None
    evidence_summary: Optional[str] = None

    @field_validator("service_id")
    @classmethod
    def validate_service_id(cls, value: str) -> str:
        return _require_non_empty(value, "service_id")

    @field_validator("last_observed_at", "last_telemetry_at")
    @classmethod
    def validate_optional_timestamps(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        return _ensure_utc_datetime(value)
