"""Tests for Phase 2 M4 unified telemetry query, aggregation, and summary APIs."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.telemetry import get_query_service
from app.core.config import Settings
from app.core.database import inventory_store
from app.main import app
from app.schemas.service import Service
from app.telemetry.models import LogRecord, MetricSample, SpanRecord, TraceRecord
from app.telemetry.query_service import TelemetryQueryService
from app.telemetry.storage import TelemetryStorage


@pytest.fixture()
def query_client(tmp_path: Path):
    db_file = tmp_path / "query_test.db"
    storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file), telemetry_query_limit=50)
    inventory_store.set_services(
        [
            Service(id="api-gateway", name="API Gateway", type="gateway"),
            Service(id="user-service", name="User Service", type="backend"),
        ]
    )

    t0 = datetime(2026, 12, 22, 10, 0, 0, tzinfo=timezone.utc)
    storage.store_metric_samples(
        [
            MetricSample(
                id="m1",
                service_id="api-gateway",
                metric_name="http.request.count",
                metric_value=10.0,
                unit="1",
                timestamp=t0,
            ),
            MetricSample(
                id="m2",
                service_id="api-gateway",
                metric_name="http.request.count",
                metric_value=40.0,
                unit="1",
                timestamp=t0 + timedelta(seconds=10),
            ),
            MetricSample(
                id="m3",
                service_id="api-gateway",
                metric_name="http.request.count",
                metric_value=5.0,  # counter reset
                unit="1",
                timestamp=t0 + timedelta(seconds=20),
            ),
        ]
    )
    storage.store_traces(
        [
            TraceRecord(
                trace_id="trace-q1",
                root_service_id="api-gateway",
                start_time=t0,
                end_time=t0 + timedelta(milliseconds=30),
                duration_ms=30.0,
                status="ERROR",
                span_count=2,
            )
        ]
    )
    storage.store_spans(
        [
            SpanRecord(
                trace_id="trace-q1",
                span_id="sp-1",
                service_id="api-gateway",
                operation_name="GET /users",
                start_time=t0,
                end_time=t0 + timedelta(milliseconds=30),
                duration_ms=30.0,
                status="OK",
            ),
            SpanRecord(
                trace_id="trace-q1",
                span_id="sp-2",
                parent_span_id="sp-1",
                service_id="user-service",
                operation_name="DB SELECT",
                start_time=t0 + timedelta(milliseconds=5),
                end_time=t0 + timedelta(milliseconds=25),
                duration_ms=20.0,
                status="ERROR",
            ),
        ]
    )
    storage.store_logs(
        [
            LogRecord(
                id="l1",
                service_id="user-service",
                timestamp=t0 + timedelta(milliseconds=10),
                severity="ERROR",
                message="Database connection timeout",
                trace_id="trace-q1",
                span_id="sp-2",
            )
        ]
    )

    qs = TelemetryQueryService(storage=storage, inventory_store=inventory_store, settings=settings)
    app.dependency_overrides[get_query_service] = lambda: qs
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_metrics_query_and_aggregation(query_client: TestClient) -> None:
    resp = query_client.get("/api/v1/telemetry/metrics?service_id=api-gateway&limit=2")
    assert resp.status_code == 200
    data = resp.json()
    assert data["returned_count"] == 2
    assert data["has_more"] is True

    agg_resp = query_client.get(
        "/api/v1/telemetry/metrics/aggregate?service_id=api-gateway&metric_name=http.request.count&aggregation=rate&interval=60"
    )
    assert agg_resp.status_code == 200
    buckets = agg_resp.json()["buckets"]
    assert len(buckets) == 1
    # (40-10) + 5 (reset) = 35 over 20s = 1.75 req/s
    assert buckets[0]["value"] == 1.75


def test_traces_logs_correlation_and_summary(query_client: TestClient) -> None:
    traces_resp = query_client.get("/api/v1/telemetry/traces?service_id=user-service")
    assert traces_resp.status_code == 200
    assert traces_resp.json()["returned_count"] == 1

    detail_resp = query_client.get("/api/v1/telemetry/traces/trace-q1")
    assert detail_resp.status_code == 200
    assert detail_resp.json()["failed_span_count"] == 1
    assert len(detail_resp.json()["spans"]) == 2

    assert query_client.get("/api/v1/telemetry/traces/missing").status_code == 404

    logs_resp = query_client.get("/api/v1/telemetry/logs?severity=ERROR&search=timeout")
    assert logs_resp.status_code == 200
    assert logs_resp.json()["returned_count"] == 1

    corr_resp = query_client.get("/api/v1/telemetry/traces/trace-q1/logs?span_id=sp-2")
    assert corr_resp.status_code == 200
    assert corr_resp.json()["returned_count"] == 1

    summary_resp = query_client.get("/api/v1/telemetry/services/user-service/summary")
    assert summary_resp.status_code == 200
    assert summary_resp.json()["service_id"] == "user-service"
    assert len(summary_resp.json()["recent_logs"]) == 1

    assert query_client.get("/api/v1/telemetry/services/unknown/summary").status_code == 404
