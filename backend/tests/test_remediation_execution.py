"""Tests for Phase 4 Milestone 4 controlled remediation execution framework."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.remediation import get_execution_service
from app.core.database import inventory_store
from app.main import app
from app.remediation.approval_service import ApprovalService
from app.remediation.approval_storage import ApprovalStorage, get_approval_storage
from app.remediation.execution.service import ExecutionService
from app.remediation.execution.storage import ExecutionStorage, get_execution_storage
from app.remediation.impact_analyzer import ImpactAnalyzer
from app.remediation.models import RemediationRecommendation
from app.remediation.recommendation_storage import (
    RecommendationStorage,
    get_recommendation_storage,
)
from app.remediation.risk_engine import RiskEngine, RiskStorage, get_risk_storage
from app.schemas.service import Service


@pytest.fixture()
def exec_env(tmp_path: Path):
    db_file = tmp_path / "exec.db"
    rec_storage = RecommendationStorage(db_path=db_file, wal_mode=True)
    risk_storage = RiskStorage(db_path=db_file, wal_mode=True)
    apr_storage = ApprovalStorage(db_path=db_file, wal_mode=True)
    exec_storage = ExecutionStorage(db_path=db_file, wal_mode=True)

    inventory_store.set_services([Service(id="auth-svc", name="Auth")])
    risk_engine = RiskEngine(risk_storage, ImpactAnalyzer(inventory_store))
    apr_svc = ApprovalService(apr_storage, rec_storage, risk_storage)
    exec_svc = ExecutionService(
        exec_storage=exec_storage,
        rec_storage=rec_storage,
        risk_storage=risk_storage,
        approval_storage=apr_storage,
        approval_service=apr_svc,
        inventory_store=inventory_store,
    )

    rec = RemediationRecommendation(
        recommendation_id="rec-ex-1",
        incident_id="inc-1",
        investigation_id="inv-1",
        target_service_id="auth-svc",
        action_category="SERVICE_RESTART",
        title="Restart auth-svc",
        description="Restart",
        supporting_evidence_ids=["ev-1"],
        expected_outcome="Recovers",
        reversibility="REVERSIBLE",
        confidence="HIGH",
    )
    rec_storage.save_recommendation(rec)
    risk_engine.assess(rec)

    app.dependency_overrides[get_recommendation_storage] = lambda: rec_storage
    app.dependency_overrides[get_risk_storage] = lambda: risk_storage
    app.dependency_overrides[get_approval_storage] = lambda: apr_storage
    app.dependency_overrides[get_execution_storage] = lambda: exec_storage
    app.dependency_overrides[get_execution_service] = lambda: exec_svc

    client = TestClient(app)
    yield client, apr_svc, rec_storage, rec
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_simulation_execution_and_preflight_protections(exec_env) -> None:
    from datetime import datetime, timezone
    from app.api.auth import get_current_user
    from app.auth.models import UserPublic, UserStatus
    from app.auth.rbac import Role

    now = datetime.now(timezone.utc)
    app.dependency_overrides[get_current_user] = lambda: UserPublic(
        user_id="usr-op",
        username="sre-op",
        role=Role.OPERATOR,
        is_admin=False,
        status=UserStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )
    client, apr_svc, _, _ = exec_env

    # Unapproved recommendation cannot be queued
    assert (
        client.post(
            "/api/v1/remediation/executions",
            json={"recommendation_id": "rec-ex-1", "requested_by": "sre-alice"},
        ).status_code
        == 409
    )

    # Approve recommendation
    apr = apr_svc.create_approval("rec-ex-1", "sre-alice")
    apr_svc.approve(apr.approval_id, "lead-bob")

    # Queue simulation execution with idempotency key
    q1 = client.post(
        "/api/v1/remediation/executions",
        json={
            "recommendation_id": "rec-ex-1",
            "requested_by": "sre-alice",
            "idempotency_key": "idem-123",
        },
    )
    assert q1.status_code == 201
    exec_id = q1.json()["execution_id"]

    # Duplicate idempotency key returns same execution
    q2 = client.post(
        "/api/v1/remediation/executions",
        json={
            "recommendation_id": "rec-ex-1",
            "requested_by": "sre-alice",
            "idempotency_key": "idem-123",
        },
    )
    assert q2.json()["execution_id"] == exec_id

    # Run simulation
    run_resp = client.post(f"/api/v1/remediation/executions/{exec_id}/run")
    assert run_resp.status_code == 200
    assert run_resp.json()["status"] == "SIMULATED"
    assert run_resp.json()["structured_result"]["simulated"] is True

    # Audit trail recorded
    audit = client.get(f"/api/v1/remediation/executions/{exec_id}/audit").json()
    assert [e["event_type"] for e in audit] == ["QUEUED", "SIMULATED"]

    # Disabled controlled adapter fails preflight safely
    q_ctrl = client.post(
        "/api/v1/remediation/executions",
        json={
            "recommendation_id": "rec-ex-1",
            "requested_by": "sre-alice",
            "execution_mode": "CONTROLLED",
            "adapter_id": "controlled-adapter",
        },
    )
    assert q_ctrl.status_code == 201
    run_ctrl = client.post(f"/api/v1/remediation/executions/{q_ctrl.json()['execution_id']}/run")
    assert run_ctrl.status_code == 200
    assert run_ctrl.json()["status"] == "REJECTED"
    assert run_ctrl.json()["error_code"] == "PREFLIGHT_FAILED"
