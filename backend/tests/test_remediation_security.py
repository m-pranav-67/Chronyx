"""Security tests for H3-M3 authenticated remediation approval & execution authorization."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.auth import get_auth_service, get_auth_storage
from app.auth.rbac import Role
from app.auth.service import AuthService
from app.auth.storage import AuthStorage
from app.main import app


@pytest.fixture()
def sec_storage(tmp_path):
    return AuthStorage(db_path=str(tmp_path / "sec_test.db"), use_wal=True)


@pytest.fixture()
def sec_service(sec_storage):
    return AuthService(storage=sec_storage, session_ttl_minutes=60)


@pytest.fixture()
def sec_client(sec_storage, sec_service):
    app.dependency_overrides[get_auth_storage] = lambda: sec_storage
    app.dependency_overrides[get_auth_service] = lambda: sec_service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_remediation_approval_endpoints_require_authentication(sec_client):
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals",
            json={"recommendation_id": "rec-1", "requested_by": "spoofed"},
        ).status_code
        == 401
    )
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals/app-1/approve",
            json={"decision_by": "spoofed", "reason": "ok"},
        ).status_code
        == 401
    )
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals/app-1/reject",
            json={"decision_by": "spoofed", "reason": "no"},
        ).status_code
        == 401
    )
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals/app-1/cancel",
            json={"actor": "spoofed", "reason": "cancel"},
        ).status_code
        == 401
    )


def test_rbac_denies_unauthorized_roles_on_approval_endpoints(sec_client, sec_service):
    sec_service.bootstrap_admin("sec_admin", "AdminPass!123")
    login_res = sec_client.post(
        "/api/v1/auth/login", json={"username": "sec_admin", "password": "AdminPass!123"}
    )
    assert login_res.status_code == 200
    admin_csrf = sec_client.cookies.get("chronyx_csrf")

    # Create VIEWER and OPERATOR
    sec_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": admin_csrf},
        json={"username": "viewer1", "password": "ViewerPass!1", "role": Role.VIEWER.value},
    )
    sec_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": admin_csrf},
        json={"username": "op1", "password": "OperatorPass!1", "role": Role.OPERATOR.value},
    )

    # VIEWER cannot create or approve
    sec_client.post(
        "/api/v1/auth/login", json={"username": "viewer1", "password": "ViewerPass!1"}
    )
    viewer_csrf = sec_client.cookies.get("chronyx_csrf")
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals",
            headers={"X-CSRF-Token": viewer_csrf},
            json={"recommendation_id": "rec-1", "requested_by": "viewer1"},
        ).status_code
        == 403
    )

    # OPERATOR cannot approve
    sec_client.post(
        "/api/v1/auth/login", json={"username": "op1", "password": "OperatorPass!1"}
    )
    op_csrf = sec_client.cookies.get("chronyx_csrf")
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals/app-1/approve",
            headers={"X-CSRF-Token": op_csrf},
            json={"decision_by": "op1", "reason": "self"},
        ).status_code
        == 403
    )


def test_execution_and_rollback_endpoints_require_auth_and_permissions(sec_client, sec_service):
    # Unauthenticated execution & rollback requests return 401
    assert (
        sec_client.post(
            "/api/v1/remediation/executions",
            json={
                "recommendation_id": "rec-1",
                "execution_mode": "SIMULATION",
                "requested_by": "spoofed",
            },
        ).status_code
        == 401
    )
    assert sec_client.post("/api/v1/remediation/executions/exec-1/run").status_code == 401
    assert (
        sec_client.patch(
            "/api/v1/remediation/rollbacks/rb-1/status",
            json={"status": "APPROVED", "actor": "spoofed", "reason": "ok"},
        ).status_code
        == 401
    )

    # VIEWER cannot execute or update rollback status (403)
    sec_service.bootstrap_admin("sec_admin2", "AdminPass!123")
    sec_client.post(
        "/api/v1/auth/login", json={"username": "sec_admin2", "password": "AdminPass!123"}
    )
    admin_csrf = sec_client.cookies.get("chronyx_csrf")
    sec_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": admin_csrf},
        json={"username": "viewer2", "password": "ViewerPass!1", "role": Role.VIEWER.value},
    )
    sec_client.post(
        "/api/v1/auth/login", json={"username": "viewer2", "password": "ViewerPass!1"}
    )
    v_csrf = sec_client.cookies.get("chronyx_csrf")
    assert (
        sec_client.post(
            "/api/v1/remediation/executions/exec-1/run",
            headers={"X-CSRF-Token": v_csrf},
        ).status_code
        == 403
    )
    assert (
        sec_client.patch(
            "/api/v1/remediation/rollbacks/rb-1/status",
            headers={"X-CSRF-Token": v_csrf},
            json={"status": "APPROVED", "actor": "viewer2", "reason": "bypass"},
        ).status_code
        == 403
    )


def test_phase1_to_4_routers_require_authentication(sec_client):
    assert sec_client.get("/api/v1/health").status_code == 200
    assert sec_client.get("/api/v1/discovery/services").status_code == 401
    assert sec_client.get("/api/v1/graph").status_code == 401
    assert sec_client.get("/api/v1/telemetry/metrics").status_code == 401
    assert sec_client.get("/api/v1/incidents").status_code == 401
    assert sec_client.get("/api/v1/rca/investigations").status_code == 401
    assert sec_client.get("/api/v1/remediation/recommendations").status_code == 401
    assert sec_client.get("/api/v1/remediation/approvals").status_code == 401
    assert sec_client.get("/api/v1/remediation/executions").status_code == 401
    assert sec_client.get("/api/v1/remediation/recovery-verifications").status_code == 401
    assert sec_client.get("/api/v1/remediation/rollbacks").status_code == 401


def test_viewer_read_access_and_role_boundaries(sec_client, sec_service):
    sec_service.bootstrap_admin("m11_admin", "AdminPass!123")
    sec_client.post(
        "/api/v1/auth/login", json={"username": "m11_admin", "password": "AdminPass!123"}
    )
    admin_csrf = sec_client.cookies.get("chronyx_csrf")

    sec_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": admin_csrf},
        json={"username": "m11_viewer", "password": "ViewerPass!1", "role": Role.VIEWER.value},
    )

    sec_client.post(
        "/api/v1/auth/login", json={"username": "m11_viewer", "password": "ViewerPass!1"}
    )
    v_csrf = sec_client.cookies.get("chronyx_csrf")

    # VIEWER can read permitted resources
    assert sec_client.get("/api/v1/discovery/services").status_code == 200
    assert sec_client.get("/api/v1/remediation/executions").status_code == 200
    assert sec_client.get("/api/v1/remediation/recovery-verifications").status_code == 200
    assert sec_client.get("/api/v1/remediation/rollbacks").status_code == 200

    # VIEWER cannot perform mutations (403)
    assert (
        sec_client.post(
            "/api/v1/remediation/approvals",
            headers={"X-CSRF-Token": v_csrf},
            json={"recommendation_id": "rec-1"},
        ).status_code
        == 403
    )
    assert (
        sec_client.post(
            "/api/v1/remediation/executions/exec-1/run",
            headers={"X-CSRF-Token": v_csrf},
        ).status_code
        == 403
    )


def test_viewer_cannot_mutate_incidents_rca_or_telemetry(sec_client, sec_service):
    sec_service.bootstrap_admin("m13_admin", "AdminPass!123")
    sec_client.post(
        "/api/v1/auth/login", json={"username": "m13_admin", "password": "AdminPass!123"}
    )
    admin_csrf = sec_client.cookies.get("chronyx_csrf")
    sec_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": admin_csrf},
        json={"username": "m13_viewer", "password": "ViewerPass!1", "role": Role.VIEWER.value},
    )
    sec_client.post(
        "/api/v1/auth/login", json={"username": "m13_viewer", "password": "ViewerPass!1"}
    )
    v_csrf = sec_client.cookies.get("chronyx_csrf")

    assert (
        sec_client.post(
            "/api/v1/incidents",
            headers={"X-CSRF-Token": v_csrf},
            json={"title": "Test", "severity": "HIGH"},
        ).status_code
        == 403
    )
    assert (
        sec_client.post(
            "/api/v1/rca/investigate",
            headers={"X-CSRF-Token": v_csrf},
            json={"incident_id": "inc-1"},
        ).status_code
        == 403
    )
    assert (
        sec_client.post(
            "/api/v1/telemetry/metrics",
            headers={"X-CSRF-Token": v_csrf},
            json={"metrics": []},
        ).status_code
        == 403
    )
