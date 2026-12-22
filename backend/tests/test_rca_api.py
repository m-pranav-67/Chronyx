"""Integration tests for Phase 3 Milestone 5 RCA API endpoints."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.incidents import get_incident_service
from app.api.rca import get_rca_orchestrator
from app.core.config import Settings, get_settings
from app.core.database import inventory_store
from app.incidents.service import IncidentService
from app.incidents.storage import IncidentStorage, get_incident_storage
from app.main import app
from app.rca.engine import RCAEngine
from app.rca.evidence_correlator import EvidenceCorrelator
from app.rca.investigation_storage import InvestigationStorage, get_investigation_storage
from app.rca.orchestrator import RCAOrchestrator
from app.schemas.service import Service, ServiceDependencyRef
from app.telemetry.models import LogRecord, MetricSample
from app.telemetry.storage import TelemetryStorage, get_telemetry_storage


@pytest.fixture()
def rca_client(tmp_path: Path):
    db_file = tmp_path / "rca_api.db"
    tel_storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    inc_storage = IncidentStorage(db_path=db_file, wal_mode=True)
    inv_storage = InvestigationStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file))

    inventory_store.set_services(
        [
            Service(
                id="api-gateway",
                name="API Gateway",
                dependencies=[ServiceDependencyRef(target="user-db")],
            ),
            Service(id="user-db", name="User DB"),
        ]
    )

    inc_svc = IncidentService(inc_storage, inventory_store)
    orch = RCAOrchestrator(
        incident_service=inc_svc,
        evidence_correlator=EvidenceCorrelator(tel_storage, inc_storage, inventory_store, settings),
        rca_engine=RCAEngine(inventory_store),
        investigation_storage=inv_storage,
    )

    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_telemetry_storage] = lambda: tel_storage
    app.dependency_overrides[get_incident_storage] = lambda: inc_storage
    app.dependency_overrides[get_investigation_storage] = lambda: inv_storage
    app.dependency_overrides[get_incident_service] = lambda: inc_svc
    app.dependency_overrides[get_rca_orchestrator] = lambda: orch

    client = TestClient(app)
    yield client, tel_storage
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_rca_api_end_to_end_and_error_cases(rca_client) -> None:
    client, tel_storage = rca_client
    now = datetime.now(timezone.utc)

    # RCA health
    health_resp = client.get("/api/v1/rca/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"

    # Unknown incident -> 404
    assert (
        client.post("/api/v1/rca/investigate", json={"incident_id": "inc-missing"}).status_code
        == 404
    )

    # Create incident + telemetry
    inc_resp = client.post(
        "/api/v1/incidents",
        json={"title": "Gateway timeout", "severity": "HIGH", "affected_services": ["api-gateway"]},
    )
    assert inc_resp.status_code == 201
    inc_id = inc_resp.json()["incident_id"]

    tel_storage.store_metric_samples(
        [
            MetricSample(
                id="m-1",
                service_id="user-db",
                metric_name="http.request.latency",
                metric_value=1500.0,
                unit="ms",
                timestamp=now,
            )
        ]
    )
    tel_storage.store_logs(
        [
            LogRecord(
                id="l-1",
                service_id="user-db",
                timestamp=now,
                severity="ERROR",
                message="DB pool exhausted",
            )
        ]
    )

    # Start investigation
    start_resp = client.post("/api/v1/rca/investigate", json={"incident_id": inc_id})
    assert start_resp.status_code == 201
    inv_id = start_resp.json()["investigation_id"]
    assert start_resp.json()["status"] == "COMPLETED"

    # List & retrieve
    list_resp = client.get(f"/api/v1/rca/investigations?incident_id={inc_id}")
    assert list_resp.status_code == 200
    assert list_resp.json()["returned_count"] == 1

    get_resp = client.get(f"/api/v1/rca/investigations/{inv_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["rca_result"]["primary_root_cause"]["service_id"] == "user-db"

    # Evidence, Graph, Timeline
    ev_resp = client.get(f"/api/v1/rca/investigations/{inv_id}/evidence")
    assert ev_resp.status_code == 200
    assert ev_resp.json()["counts_by_type"]["METRIC"] == 1

    graph_resp = client.get(f"/api/v1/rca/investigations/{inv_id}/graph")
    assert graph_resp.status_code == 200
    assert graph_resp.json()["primary_root_cause"]["service_id"] == "user-db"

    tl_resp = client.get(f"/api/v1/rca/investigations/{inv_id}/timeline")
    assert tl_resp.status_code == 200
    assert len(tl_resp.json()) >= 7

    # Unknown investigation -> 404
    assert client.get("/api/v1/rca/investigations/inv-missing").status_code == 404
