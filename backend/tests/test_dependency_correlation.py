"""Tests for Phase 2 M3 runtime dependency correlation and API endpoints."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.telemetry import get_dependency_correlator
from app.core.database import inventory_store
from app.main import app
from app.schemas.service import Service, ServiceDependencyRef
from app.telemetry.dependency_correlator import RuntimeDependencyCorrelator
from app.telemetry.models import SpanRecord
from app.telemetry.storage import TelemetryStorage


@pytest.fixture()
def corr_env(tmp_path: Path):
    db_file = tmp_path / "corr_test.db"
    storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    inventory_store.set_services(
        [
            Service(
                id="api-gateway",
                name="API Gateway",
                dependencies=[
                    ServiceDependencyRef(target="user-service"),
                    ServiceDependencyRef(target="billing-service"),
                ],
            ),
            Service(id="user-service", name="User Service"),
            Service(id="billing-service", name="Billing Service"),
        ]
    )
    correlator = RuntimeDependencyCorrelator(storage=storage, inventory_store=inventory_store)
    app.dependency_overrides[get_dependency_correlator] = lambda: correlator
    client = TestClient(app)
    yield client, storage, correlator
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_observed_declared_only_and_unverified_dependencies(corr_env) -> None:
    client, storage, correlator = corr_env
    t0 = datetime.now(timezone.utc)
    t1 = t0 + timedelta(milliseconds=10)

    storage.store_spans(
        [
            # Valid cross-service evidence: api-gateway -> user-service
            SpanRecord(
                trace_id="t1",
                span_id="s1",
                service_id="api-gateway",
                operation_name="GET /users",
                start_time=t0,
                end_time=t1,
                duration_ms=10.0,
                span_kind="CLIENT",
                attributes={"peer.service": "user-service"},
            ),
            # Unrelated span in same trace without destination attributes -> must NOT create dependency
            SpanRecord(
                trace_id="t1",
                span_id="s2",
                service_id="billing-service",
                operation_name="internal_job",
                start_time=t0,
                end_time=t1,
                duration_ms=5.0,
                span_kind="INTERNAL",
                attributes={},
            ),
            # Candidate destination not in inventory -> UNVERIFIED
            SpanRecord(
                trace_id="t2",
                span_id="s3",
                service_id="user-service",
                operation_name="GET /ext",
                start_time=t0,
                end_time=t1,
                duration_ms=8.0,
                span_kind="CLIENT",
                attributes={"server.address": "external-auth.internal"},
            ),
        ]
    )

    deps = correlator.correlate()
    by_key = {(d.source_service_id, d.target_service_id, d.classification): d for d in deps}

    assert ("api-gateway", "user-service", "OBSERVED") in by_key
    assert ("api-gateway", "billing-service", "DECLARED_ONLY") in by_key
    assert ("user-service", "external-auth.internal", "UNVERIFIED") in by_key
    assert ("api-gateway", "billing-service", "OBSERVED") not in by_key

    resp = client.get("/api/v1/telemetry/dependencies")
    assert resp.status_code == 200
    assert len(resp.json()) == 3

    svc_resp = client.get("/api/v1/telemetry/dependencies/user-service")
    assert svc_resp.status_code == 200
    assert len(svc_resp.json()) == 2
