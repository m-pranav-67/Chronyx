"""Tests for Phase 4 Milestone 3 human approval and authorization workflow."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.remediation import get_approval_service
from app.main import app
from app.remediation.approval_service import ApprovalConflictError, ApprovalService
from app.remediation.approval_storage import ApprovalStorage, get_approval_storage
from app.remediation.impact_analyzer import ImpactAnalyzer
from app.remediation.models import RemediationRecommendation
from app.remediation.recommendation_storage import (
    RecommendationStorage,
    get_recommendation_storage,
)
from app.remediation.risk_engine import RiskEngine, RiskStorage, get_risk_storage
from app.core.database import inventory_store
from app.schemas.service import Service


@pytest.fixture()
def approval_env(tmp_path: Path):
    db_file = tmp_path / "approvals.db"
    rec_storage = RecommendationStorage(db_path=db_file, wal_mode=True)
    risk_storage = RiskStorage(db_path=db_file, wal_mode=True)
    apr_storage = ApprovalStorage(db_path=db_file, wal_mode=True)

    inventory_store.set_services([Service(id="auth-svc", name="Auth")])
    risk_engine = RiskEngine(risk_storage, ImpactAnalyzer(inventory_store))

    rec = RemediationRecommendation(
        recommendation_id="rec-apr-1",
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

    svc = ApprovalService(apr_storage, rec_storage, risk_storage)
    app.dependency_overrides[get_recommendation_storage] = lambda: rec_storage
    app.dependency_overrides[get_risk_storage] = lambda: risk_storage
    app.dependency_overrides[get_approval_storage] = lambda: apr_storage
    app.dependency_overrides[get_approval_service] = lambda: svc

    client = TestClient(app)
    yield client, svc, rec_storage, apr_storage, rec
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_approval_lifecycle_and_authorization(approval_env) -> None:
    from datetime import datetime, timezone
    from app.api.auth import get_current_user
    from app.auth.models import UserPublic, UserStatus
    from app.auth.rbac import Role

    client, _, _, _, _ = approval_env
    now = datetime.now(timezone.utc)
    op_user = UserPublic(
        user_id="usr-alice",
        username="sre-alice",
        role=Role.OPERATOR,
        is_admin=False,
        status=UserStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )
    approver_user = UserPublic(
        user_id="usr-bob",
        username="lead-bob",
        role=Role.APPROVER,
        is_admin=False,
        status=UserStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )

    # Create approval as OPERATOR
    app.dependency_overrides[get_current_user] = lambda: op_user
    create_resp = client.post(
        "/api/v1/remediation/approvals",
        json={"recommendation_id": "rec-apr-1", "requested_by": "sre-alice", "ttl_minutes": 30},
    )
    assert create_resp.status_code == 201
    apr_id = create_resp.json()["approval_id"]
    assert create_resp.json()["requested_by"] == "usr-alice"

    # Pending is NOT authorized
    auth_pending = client.get("/api/v1/remediation/recommendations/rec-apr-1/authorization").json()
    assert auth_pending["authorized"] is False

    # Approve as APPROVER (different user)
    app.dependency_overrides[get_current_user] = lambda: approver_user
    apr_resp = client.post(
        f"/api/v1/remediation/approvals/{apr_id}/approve",
        json={"decision_by": "lead-bob", "reason": "Verified impact"},
    )
    assert apr_resp.status_code == 200
    assert apr_resp.json()["status"] == "APPROVED"
    assert apr_resp.json()["decision_by"] == "usr-bob"

    # Now authorized
    auth_ok = client.get("/api/v1/remediation/recommendations/rec-apr-1/authorization").json()
    assert auth_ok["authorized"] is True
    assert auth_ok["approval_id"] == apr_id

    # Duplicate approval rejected (409)
    assert (
        client.post(
            f"/api/v1/remediation/approvals/{apr_id}/approve",
            json={"decision_by": "lead-bob"},
        ).status_code
        == 409
    )

    # Audit trail has CREATED + APPROVED
    audit = client.get(f"/api/v1/remediation/approvals/{apr_id}/audit").json()
    assert [e["event_type"] for e in audit] == ["CREATED", "APPROVED"]


def test_stale_payload_and_expiry_rejection(approval_env) -> None:
    _, svc, rec_storage, _, rec = approval_env
    now = datetime.now(timezone.utc)

    req = svc.create_approval("rec-apr-1", "sre-alice", ttl_minutes=5, now=now)

    # Expiry check
    with pytest.raises(ApprovalConflictError, match="EXPIRED"):
        svc.approve(req.approval_id, "lead-bob", now=now + timedelta(minutes=10))

    # Stale payload check
    req2 = svc.create_approval("rec-apr-1", "sre-alice", ttl_minutes=30, now=now)
    rec.action_category = "CONFIGURATION_RESTORE"
    rec_storage.save_recommendation(rec)

    with pytest.raises(ApprovalConflictError, match="stale"):
        svc.approve(req2.approval_id, "lead-bob", now=now + timedelta(minutes=1))
