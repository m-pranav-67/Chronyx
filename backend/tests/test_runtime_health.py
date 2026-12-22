"""Tests for Phase 2 M3 runtime health evaluator and API endpoints."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.telemetry import get_health_evaluator
from app.core.config import Settings
from app.core.database import inventory_store
from app.main import app
from app.schemas.service import Service
from app.telemetry.health_evaluator import RuntimeHealthEvaluator
from app.telemetry.models import MetricSample
from app.telemetry.rules import HealthRules
from app.telemetry.storage import TelemetryStorage, get_telemetry_storage


@pytest.fixture()
def health_env(tmp_path: Path):
    db_file = tmp_path / "health_test.db"
    storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    settings = Settings(
        telemetry_db_path=str(db_file),
        health_telemetry_max_age_seconds=120,
        health_evaluation_window_seconds=300,
        health_cpu_degraded_percent=80.0,
        health_memory_degraded_percent=85.0,
        health_latency_degraded_ms=500.0,
        health_error_rate_degraded_percent=5.0,
    )
    rules = HealthRules.from_settings(settings)
    inventory_store.set_services(
        [
            Service(id="api-gateway", name="API Gateway", type="gateway"),
            Service(id="user-service", name="User Service", type="backend"),
        ]
    )
    evaluator = RuntimeHealthEvaluator(
        storage=storage, inventory_store=inventory_store, rules=rules
    )
    app.dependency_overrides[get_telemetry_storage] = lambda: storage
    app.dependency_overrides[get_health_evaluator] = lambda: evaluator
    client = TestClient(app)
    yield client, storage, evaluator
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_no_telemetry_and_stale_telemetry_produce_unknown(health_env) -> None:
    _, storage, evaluator = health_env
    now = datetime.now(timezone.utc)

    # No telemetry -> UNKNOWN
    res_empty = evaluator.evaluate_service("api-gateway", now=now)
    assert res_empty.status == "UNKNOWN"

    # Stale telemetry -> UNKNOWN
    storage.store_metric_samples(
        [
            MetricSample(
                service_id="api-gateway",
                metric_name="cpu.utilization",
                metric_value=10.0,
                unit="%",
                timestamp=now - timedelta(seconds=200),
            )
        ]
    )
    res_stale = evaluator.evaluate_service("api-gateway", now=now)
    assert res_stale.status == "UNKNOWN"
    assert res_stale.staleness_seconds is not None


def test_healthy_degraded_and_unavailable_precedence(health_env) -> None:
    _, storage, evaluator = health_env
    now = datetime.now(timezone.utc)

    # Fresh valid telemetry -> HEALTHY
    storage.store_metric_samples(
        [
            MetricSample(
                service_id="api-gateway",
                metric_name="cpu.utilization",
                metric_value=25.0,
                unit="%",
                timestamp=now,
            ),
            MetricSample(
                service_id="api-gateway",
                metric_name="http.request.count",
                metric_value=100.0,
                timestamp=now,
            ),
            MetricSample(
                service_id="api-gateway",
                metric_name="http.error.count",
                metric_value=1.0,
                timestamp=now,
            ),
        ]
    )
    res_healthy = evaluator.evaluate_service("api-gateway", now=now)
    assert res_healthy.status == "HEALTHY"
    assert res_healthy.evidence_count >= 2

    # High CPU -> DEGRADED
    storage.store_metric_samples(
        [
            MetricSample(
                service_id="user-service",
                metric_name="cpu.utilization",
                metric_value=92.0,
                unit="%",
                timestamp=now,
            )
        ]
    )
    res_degraded = evaluator.evaluate_service("user-service", now=now)
    assert res_degraded.status == "DEGRADED"

    # Explicit unavailability overrides healthy/degraded -> UNAVAILABLE
    storage.store_metric_samples(
        [
            MetricSample(
                service_id="user-service",
                metric_name="service.availability",
                metric_value=0.0,
                timestamp=now,
            )
        ]
    )
    res_unavail = evaluator.evaluate_service("user-service", now=now)
    assert res_unavail.status == "UNAVAILABLE"


def test_health_api_endpoints(health_env) -> None:
    client, _, _ = health_env

    eval_resp = client.post("/api/v1/telemetry/health/evaluate")
    assert eval_resp.status_code == 200
    assert len(eval_resp.json()) == 2

    all_resp = client.get("/api/v1/telemetry/health")
    assert all_resp.status_code == 200
    assert all(item["status"] == "UNKNOWN" for item in all_resp.json())

    one_resp = client.get("/api/v1/telemetry/health/api-gateway")
    assert one_resp.status_code == 200
    assert one_resp.json()["service_id"] == "api-gateway"

    missing_resp = client.get("/api/v1/telemetry/health/does-not-exist")
    assert missing_resp.status_code == 404
