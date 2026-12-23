"""Tests for H3-M2 RBAC, user administration, role migration, and CSRF protection."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.auth import get_auth_service, get_auth_storage
from app.auth.models import UserStatus
from app.auth.rbac import Permission, Role, get_permissions_for_role
from app.auth.service import AuthService
from app.auth.storage import AuthStorage
from app.main import app


@pytest.fixture()
def rbac_storage(tmp_path):
    return AuthStorage(db_path=str(tmp_path / "rbac_test.db"), use_wal=True)


@pytest.fixture()
def rbac_service(rbac_storage):
    return AuthService(storage=rbac_storage, session_ttl_minutes=60)


@pytest.fixture()
def rbac_client(rbac_storage, rbac_service):
    app.dependency_overrides[get_auth_storage] = lambda: rbac_storage
    app.dependency_overrides[get_auth_service] = lambda: rbac_service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert res.status_code == 200, res.text
    csrf = client.cookies.get("chronyx_csrf")
    assert csrf is not None
    return csrf


def test_role_permission_mapping():
    assert Permission.USERS_MANAGE in get_permissions_for_role(Role.ADMIN)
    assert Permission.APPROVALS_DECIDE not in get_permissions_for_role(Role.OPERATOR)
    assert Permission.APPROVALS_DECIDE in get_permissions_for_role(Role.APPROVER)
    assert Permission.EXECUTIONS_EXECUTE not in get_permissions_for_role(Role.APPROVER)
    assert Permission.USERS_MANAGE not in get_permissions_for_role(Role.VIEWER)


def test_role_migration_preserves_existing_users(tmp_path):
    db_path = str(tmp_path / "legacy.db")
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE auth_users (
                user_id TEXT PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                display_name TEXT,
                is_admin INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_login_at TEXT
            );
            """
        )
        now = datetime.now(timezone.utc).isoformat()
        conn.execute(
            "INSERT INTO auth_users VALUES ('u1', 'legacy_admin', 'h1', 'Admin', 1, 'ACTIVE', ?, ?, NULL)",
            (now, now),
        )
        conn.execute(
            "INSERT INTO auth_users VALUES ('u2', 'legacy_user', 'h2', 'User', 0, 'ACTIVE', ?, ?, NULL)",
            (now, now),
        )

    storage = AuthStorage(db_path=db_path)
    admin = storage.get_user_by_id("u1")
    user = storage.get_user_by_id("u2")
    assert admin is not None and admin.role == Role.ADMIN
    assert user is not None and user.role == Role.VIEWER


def test_user_admin_rbac_and_csrf_enforcement(rbac_client, rbac_service):
    # Unauthenticated access returns 401
    assert rbac_client.get("/api/v1/users").status_code == 401

    admin = rbac_service.bootstrap_admin("root_admin", "RootPass!123")
    csrf = _login(rbac_client, "root_admin", "RootPass!123")

    # Missing CSRF token on POST is rejected with 403
    res_no_csrf = rbac_client.post(
        "/api/v1/users",
        json={"username": "op1", "password": "OpPassword!1", "role": "OPERATOR"},
    )
    assert res_no_csrf.status_code == 403

    # Invalid CSRF token is rejected with 403
    res_bad_csrf = rbac_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": "invalid-token"},
        json={"username": "op1", "password": "OpPassword!1", "role": "OPERATOR"},
    )
    assert res_bad_csrf.status_code == 403

    # Valid CSRF token creates OPERATOR user
    res_op = rbac_client.post(
        "/api/v1/users",
        headers={"X-CSRF-Token": csrf},
        json={"username": "op1", "password": "OpPassword!1", "role": "OPERATOR"},
    )
    assert res_op.status_code == 201
    op_id = res_op.json()["user_id"]

    # Cannot disable last active admin
    res_disable_last = rbac_client.patch(
        f"/api/v1/users/{admin.user_id}/status",
        headers={"X-CSRF-Token": csrf},
        json={"status": UserStatus.DISABLED.value},
    )
    assert res_disable_last.status_code == 409

    # Login as OPERATOR: cannot create users or change own role (403)
    op_csrf = _login(rbac_client, "op1", "OpPassword!1")
    assert rbac_client.get("/api/v1/users").status_code == 403
    assert (
        rbac_client.patch(
            f"/api/v1/users/{op_id}/role",
            headers={"X-CSRF-Token": op_csrf},
            json={"role": "ADMIN"},
        ).status_code
        == 403
    )
