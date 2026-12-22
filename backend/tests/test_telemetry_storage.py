"""Tests for Phase 2 Milestone 1 telemetry models and SQLite WAL storage."""

from datetime import datetime, timedelta, timezone
import math
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.telemetry.models import (
    LogRecord,
    MetricSample,
    RuntimeServiceStatus,
    SpanRecord,
    TraceRecord,
)
from app.telemetry.storage import TelemetryStorage


def test_pydantic_validation_and_invalid_inputs() -> None:
    now = datetime.now(timezone.utc)

    # Naive timestamp rejected
    with pytest.raises(ValidationError, match="timezone-aware"):
        MetricSample(
            service_id="api",
            metric_name="cpu.utilization",
            metric_value=0.45,
            timestamp=datetime(2026, 1, 1, 12, 0, 0),
        )

    # Non-finite metric value rejected
    with pytest.raises(ValidationError, match="finite"):
        MetricSample(
            service_id="api",
            metric_name="cpu.utilization",
            metric_value=math.nan,
            timestamp=now,
        )

    # Span end_time < start_time and self-parent rejected
    with pytest.raises(ValidationError, match="end_time"):
        SpanRecord(
            trace_id="t1",
            span_id="s1",
            service_id="api",
            operation_name="GET /health",
            start_time=now,
            end_time=now - timedelta(seconds=1),
            duration_ms=0.0,
        )

    with pytest.raises(ValidationError, match="parent_span_id"):
        SpanRecord(
            trace_id="t1",
            span_id="s1",
            parent_span_id="s1",
            service_id="api",
            operation_name="GET /health",
            start_time=now,
            end_time=now,
            duration_ms=0.0,
        )

    # RuntimeServiceStatus defaults to UNKNOWN
    status = RuntimeServiceStatus(service_id="api")
    assert status.status == "UNKNOWN"


def test_sqlite_persistence_filtering_and_restart(tmp_path: Path) -> None:
    db_file = tmp_path / "telemetry.db"
    now = datetime.now(timezone.utc)

    storage = TelemetryStorage(db_path=db_file, wal_mode=True, retention_hours=24)

    storage.store_metric_samples(
        [
            MetricSample(
                service_id="svc-a",
                metric_name="http.request.count",
                metric_value=42.0,
                unit="1",
                timestamp=now,
            ),
            MetricSample(
                service_id="svc-b",
                metric_name="http.request.count",
                metric_value=7.0,
                unit="1",
                timestamp=now,
            ),
        ]
    )
    storage.store_traces(
        [
            TraceRecord(
                trace_id="trace-123",
                root_service_id="svc-a",
                start_time=now,
                end_time=now + timedelta(milliseconds=15),
                duration_ms=15.0,
                status="OK",
                span_count=1,
            )
        ]
    )
    storage.store_spans(
        [
            SpanRecord(
                trace_id="trace-123",
                span_id="span-1",
                service_id="svc-a",
                operation_name="GET /items",
                start_time=now,
                end_time=now + timedelta(milliseconds=15),
                duration_ms=15.0,
                status="OK",
            )
        ]
    )
    storage.store_logs(
        [
            LogRecord(
                service_id="svc-a",
                timestamp=now,
                severity="INFO",
                message="Request completed",
                trace_id="trace-123",
                span_id="span-1",
            )
        ]
    )
    storage.store_runtime_observation(
        RuntimeServiceStatus(
            service_id="svc-a",
            status="UNKNOWN",
            last_observed_at=now,
            last_telemetry_at=now,
            observation_source="otlp",
        )
    )

    # Re-open storage to verify persistence across restarts
    restarted = TelemetryStorage(db_path=db_file, wal_mode=True, retention_hours=24)
    assert len(restarted.get_metrics_by_service("svc-a")) == 1
    assert len(restarted.get_metrics_by_service("svc-b")) == 1
    assert len(restarted.get_spans_by_trace("trace-123")) == 1
    assert len(restarted.get_logs_by_service("svc-a")) == 1
    assert len(restarted.get_logs_by_trace("trace-123")) == 1
    assert len(restarted.get_recent_observations()) == 1


def test_retention_pruning(tmp_path: Path) -> None:
    db_file = tmp_path / "retention.db"
    now = datetime.now(timezone.utc)
    old = now - timedelta(hours=48)

    storage = TelemetryStorage(db_path=db_file, retention_hours=24)
    storage.store_metric_samples(
        [
            MetricSample(
                service_id="svc-a",
                metric_name="cpu",
                metric_value=0.1,
                timestamp=old,
            ),
            MetricSample(
                service_id="svc-a",
                metric_name="cpu",
                metric_value=0.2,
                timestamp=now,
            ),
        ]
    )

    deleted = storage.delete_expired_records(now=now)
    assert deleted["metric_samples"] == 1
    remaining = storage.get_metrics_by_service("svc-a")
    assert len(remaining) == 1
    assert remaining[0].metric_value == 0.2
