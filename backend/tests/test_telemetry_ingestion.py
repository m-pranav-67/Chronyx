"""Tests for Phase 2 Milestone 2 telemetry ingestion endpoints and service."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from app.api.telemetry import get_telemetry_ingestor
from app.core.config import Settings, get_settings
from app.core.database import inventory_store
from app.main import app
from app.schemas.service import Service
from app.telemetry.ingestor import TelemetryIngestor
from app.telemetry.storage import TelemetryStorage


@pytest.fixture()
def isolated_client(tmp_path: Path):
    db_file = tmp_path / "ingest_test.db"
    storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file), telemetry_max_batch_size=5)

    inventory_store.set_services(
        [
            Service(id="api-gateway", name="API Gateway", type="gateway"),
            Service(id="user-service", name="User Service", type="backend"),
        ]
    )

    app.dependency_overrides[get_telemetry_ingestor] = lambda: TelemetryIngestor(
        storage=storage, inventory_store=inventory_store, settings=settings
    )
    client = TestClient(app)
    yield client, storage
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_metrics_ingestion_valid_invalid_and_duplicates(isolated_client) -> None:
    client, storage = isolated_client
    now = datetime.now(timezone.utc).isoformat()

    resp = client.post(
        "/api/v1/telemetry/metrics",
        json={
            "metrics": [
                {
                    "id": "m-1",
                    "service_id": "api-gateway",
                    "metric_name": "cpu.utilization",
                    "metric_value": 42.5,
                    "unit": "%",
                    "timestamp": now,
                }
            ]
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["accepted_count"] == 1
    assert data["ingestion_status"] == "accepted"
    assert len(storage.get_metrics_by_service("api-gateway")) == 1

    # Duplicate retry
    dup_resp = client.post(
        "/api/v1/telemetry/metrics",
        json={
            "metrics": [
                {
                    "id": "m-1",
                    "service_id": "api-gateway",
                    "metric_name": "cpu.utilization",
                    "metric_value": 42.5,
                    "unit": "%",
                    "timestamp": now,
                }
            ]
        },
    )
    assert dup_resp.status_code == 200
    assert dup_resp.json()["duplicate_count"] == 1
    assert dup_resp.json()["accepted_count"] == 0

    # Partial acceptance: 1 valid + 1 unknown service + 1 out-of-range %
    partial_resp = client.post(
        "/api/v1/telemetry/metrics",
        json={
            "metrics": [
                {
                    "id": "m-2",
                    "service_id": "api-gateway",
                    "metric_name": "memory.utilization",
                    "metric_value": 60.0,
                    "unit": "%",
                    "timestamp": now,
                },
                {
                    "service_id": "unknown-svc",
                    "metric_name": "cpu.utilization",
                    "metric_value": 10.0,
                    "unit": "%",
                    "timestamp": now,
                },
                {
                    "service_id": "api-gateway",
                    "metric_name": "cpu.utilization",
                    "metric_value": 150.0,
                    "unit": "%",
                    "timestamp": now,
                },
            ]
        },
    )
    assert partial_resp.status_code == 207
    pdata = partial_resp.json()
    assert pdata["accepted_count"] == 1
    assert pdata["rejected_count"] == 2
    assert pdata["ingestion_status"] == "partially_accepted"


def test_traces_ingestion_out_of_order_and_validation(isolated_client) -> None:
    client, storage = isolated_client
    t0 = datetime.now(timezone.utc)
    t1 = t0 + timedelta(milliseconds=25)

    # Child span arrives before parent span (out-of-order)
    resp = client.post(
        "/api/v1/telemetry/traces",
        json={
            "spans": [
                {
                    "trace_id": "trace-abc",
                    "span_id": "span-child",
                    "parent_span_id": "span-root",
                    "service_id": "user-service",
                    "operation_name": "SELECT users",
                    "start_time": t0.isoformat(),
                    "end_time": t1.isoformat(),
                    "duration_ms": 25.0,
                    "status": "OK",
                }
            ]
        },
    )
    assert resp.status_code == 200
    assert resp.json()["accepted_count"] == 1
    assert len(storage.get_spans_by_trace("trace-abc")) == 1

    # Invalid trace_id & duration mismatch
    bad_resp = client.post(
        "/api/v1/telemetry/traces",
        json={
            "spans": [
                {
                    "trace_id": "bad trace!",
                    "span_id": "s1",
                    "service_id": "api-gateway",
                    "operation_name": "GET /",
                    "start_time": t0.isoformat(),
                    "end_time": t1.isoformat(),
                    "duration_ms": 25.0,
                }
            ]
        },
    )
    assert bad_resp.status_code == 422
    assert bad_resp.json()["ingestion_status"] == "rejected"


def test_logs_ingestion_with_and_without_trace_id(isolated_client) -> None:
    client, storage = isolated_client
    now = datetime.now(timezone.utc).isoformat()

    resp = client.post(
        "/api/v1/telemetry/logs",
        json={
            "logs": [
                {
                    "id": "log-1",
                    "service_id": "api-gateway",
                    "timestamp": now,
                    "severity": "INFO",
                    "message": "Gateway started",
                },
                {
                    "id": "log-2",
                    "service_id": "user-service",
                    "timestamp": now,
                    "severity": "ERROR",
                    "message": "User lookup failed",
                    "trace_id": "trace-abc",
                    "span_id": "span-child",
                },
            ]
        },
    )
    assert resp.status_code == 200
    assert resp.json()["accepted_count"] == 2
    assert len(storage.get_logs_by_service("api-gateway")) == 1
    assert len(storage.get_logs_by_trace("trace-abc")) == 1


def test_batch_limit_and_database_failure_handling(isolated_client) -> None:
    client, storage = isolated_client
    now = datetime.now(timezone.utc).isoformat()

    # Batch limit is 5 in fixture
    oversized = [
        {
            "service_id": "api-gateway",
            "metric_name": "cpu.utilization",
            "metric_value": 10.0,
            "unit": "%",
            "timestamp": now,
        }
        for _ in range(6)
    ]
    limit_resp = client.post("/api/v1/telemetry/metrics", json={"metrics": oversized})
    assert limit_resp.status_code == 422
    assert limit_resp.json()["errors"][0]["category"] == "batch_limit_exceeded"

    # Simulate SQLite write failure
    with patch.object(storage, "store_metric_samples", side_effect=sqlite3.OperationalError("disk full")):
        fail_resp = client.post(
            "/api/v1/telemetry/metrics",
            json={
                "metrics": [
                    {
                        "id": "m-fail",
                        "service_id": "api-gateway",
                        "metric_name": "cpu.utilization",
                        "metric_value": 10.0,
                        "unit": "%",
                        "timestamp": now,
                    }
                ]
            },
        )
        assert fail_resp.status_code == 500
        assert fail_resp.json()["ingestion_status"] == "failed"
