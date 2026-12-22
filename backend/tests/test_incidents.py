"""Tests for Phase 3 Milestone 1 incident detection and management."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.incidents import get_incident_detector, get_incident_service
from app.core.config import Settings
from app.core.database import inventory_store
from app.incidents.detector import IncidentDetector
from app.incidents.service import IncidentService
from app.incidents.storage import IncidentStorage
from app.main import app
from app.schemas.service import Service
from app.telemetry.health_evaluator import RuntimeHealthEvaluator
from app.telemetry.models import MetricSample
from app.telemetry.rules import HealthRules
from app.telemetry.storage import TelemetryStorage


@pytest.fixture()
def incident_env(tmp_path: Path):
    db_file = tmp_path / "incident_test.db"
    inc_storage = IncidentStorage(db_path=db_file, wal_mode=True)
    tel_storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file), health_cpu_degraded_percent=80.0)
    rules = HealthRules.from_settings(settings)

    inventory_store.set_services(
        [
            Service(id="api-gateway", name="API Gateway", type="gateway"),
            Service(id="user-service", name="User Service", type="backend"),
        ]
    )

    evaluator = RuntimeHealthEvaluator(
        storage=tel_storage, inventory_store=inventory_store, rules=rules
    )
    svc = IncidentService(storage=inc_storage, inventory_store=inventory_store)
    detector = IncidentDetector(incident_storage=inc_storage, health_evaluator=evaluator)

    app.dependency_overrides[get_incident_service] = lambda: svc
    app.dependency_overrides[get_incident_detector] = lambda: detector
    client = TestClient(app)
    yield client, inc_storage, tel_storage, db_file
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_incident_crud_transitions_and_persistence(incident_env) -> None:
    client, _, _, db_file = incident_env

    # Invalid service ID rejected
    bad_resp = client.post(
        "/api/v1/incidents",
        json={"title": "Bad", "affected_services": ["unknown-svc"]},
    )
    assert bad_resp.status_code == 422

    # Create valid incident
    create_resp = client.post(
        "/api/v1/incidents",
        json={
            "title": "High CPU on api-gateway",
            "severity": "HIGH",
            "affected_services": ["api-gateway"],
            "evidence_refs": ["m-1"],
        },
    )
    assert create_resp.status_code == 201
    inc_id = create_resp.json()["incident_id"]

    # Retrieve & list
    assert client.get(f"/api/v1/incidents/{inc_id}").status_code == 200
    list_resp = client.get("/api/v1/incidents?limit=10")
    assert list_resp.status_code == 200
    assert list_resp.json()["returned_count"] == 1

    # Valid transition: OPEN -> INVESTIGATING -> RESOLVED
    assert (
        client.patch(
            f"/api/v1/incidents/{inc_id}", json={"status": "INVESTIGATING"}
        ).status_code
        == 200
    )
    res_resp = client.patch(
        f"/api/v1/incidents/{inc_id}", json={"status": "RESOLVED"}
    )
    assert res_resp.status_code == 200
    assert res_resp.json()["resolved_at"] is not None

    # Invalid transition: RESOLVED -> INVESTIGATING
    assert (
        client.patch(
            f"/api/v1/incidents/{inc_id}", json={"status": "INVESTIGATING"}
        ).status_code
        == 422
    )

    # Timeline recorded
    tl_resp = client.get(f"/api/v1/incidents/{inc_id}/timeline")
    assert tl_resp.status_code == 200
    assert len(tl_resp.json()) >= 3

    # Persistence across storage reopen
    reopened = IncidentStorage(db_path=db_file, wal_mode=True)
    assert reopened.get_incident(inc_id) is not None


def test_incident_detection_and_deduplication(incident_env) -> None:
    client, _, tel_storage, _ = incident_env
    now = datetime.now(timezone.utc)

    # UNKNOWN health (no telemetry) must NOT create incidents
    empty_detect = client.post("/api/v1/incidents/detect")
    assert empty_detect.status_code == 200
    assert empty_detect.json() == []

    # Persist UNAVAILABLE + DEGRADED telemetry
    tel_storage.store_metric_samples(
        [
            MetricSample(
                id="m-unavail",
                service_id="api-gateway",
                metric_name="service.availability",
                metric_value=0.0,
                timestamp=now,
            ),
            MetricSample(
                id="m-cpu",
                service_id="user-service",
                metric_name="cpu.utilization",
                metric_value=95.0,
                unit="%",
                timestamp=now,
            ),
        ]
    )

    first_detect = client.post("/api/v1/incidents/detect")
    assert first_detect.status_code == 200
    assert len(first_detect.json()) == 2

    # Repeated detection deduplicates instead of creating new incidents
    second_detect = client.post("/api/v1/incidents/detect")
    assert second_detect.status_code == 200
    assert len(second_detect.json()) == 2

    all_incidents = client.get("/api/v1/incidents").json()
    assert all_incidents["returned_count"] == 2
