"""Tests for H3-M1 user identity, Argon2id hashing, opaque sessions, and auth API."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.api.auth import get_auth_service
from app.auth.models import UserRecord, UserStatus
from app.auth.password import hash_password, verify_password
from app.auth.service import (
    AuthService,
    AuthenticationError,
    BootstrapConflictError,
    RateLimitExceededError,
)
from app.auth.storage import AuthStorage, hash_session_token
from app.main import app


@pytest.fixture()
def auth_storage(tmp_path):
    return AuthStorage(db_path=str(tmp_path / "auth_test.db"), use_wal=True)


@pytest.fixture()
def auth_service(auth_storage):
    return AuthService(
        storage=auth_storage,
        session_ttl_minutes=60,
        max_login_attempts=3,
        login_window_seconds=300,
    )


@pytest.fixture()
def auth_client(auth_service):
    app.dependency_overrides[get_auth_service] = lambda: auth_service
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_password_hashing_and_verification():
    hashed = hash_password("correct-horse-battery-staple")
    assert hashed != "correct-horse-battery-staple"
    assert hashed.startswith("$argon2id$")
    assert verify_password("correct-horse-battery-staple", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_bootstrap_admin_and_refusal_when_admin_exists(auth_service):
    admin = auth_service.bootstrap_admin("admin1", "StrongPass!123", "Primary Admin")
    assert admin.username == "admin1"
    assert admin.is_admin is True
    assert not hasattr(admin, "password_hash")

    with pytest.raises(BootstrapConflictError):
        auth_service.bootstrap_admin("admin2", "AnotherPass!123")


def test_user_uniqueness_enforced(auth_storage):
    now = datetime.now(timezone.utc)
    u1 = UserRecord(
        user_id=f"usr-{uuid.uuid4().hex[:8]}",
        username="unique_user",
        password_hash=hash_password("Pass123!"),
        created_at=now,
        updated_at=now,
    )
    auth_storage.create_user(u1)

    u2 = u1.model_copy(update={"user_id": f"usr-{uuid.uuid4().hex[:8]}"})
    with pytest.raises(sqlite3.IntegrityError):
        auth_storage.create_user(u2)


def test_login_logout_me_and_session_persistence(auth_client, auth_service, auth_storage):
    auth_service.bootstrap_admin("sre_admin", "SreSecret!2026")

    # Unauthenticated /me fails
    assert auth_client.get("/api/v1/auth/me").status_code == 401

    # Unknown username & wrong password return generic 401
    r_unknown = auth_client.post(
        "/api/v1/auth/login", json={"username": "nobody", "password": "x"}
    )
    r_wrong = auth_client.post(
        "/api/v1/auth/login", json={"username": "sre_admin", "password": "wrong"}
    )
    assert r_unknown.status_code == 401
    assert r_wrong.status_code == 401
    assert r_unknown.json()["detail"] == r_wrong.json()["detail"]

    # Successful login sets HttpOnly cookie
    r_ok = auth_client.post(
        "/api/v1/auth/login", json={"username": "sre_admin", "password": "SreSecret!2026"}
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["user"]["username"] == "sre_admin"
    assert "password_hash" not in r_ok.json()["user"]
    raw_cookie = auth_client.cookies.get("chronyx_session")
    assert raw_cookie is not None

    # Raw token is not stored in DB; only hash is stored
    assert auth_storage.get_session_by_token_hash(raw_cookie) is None
    assert auth_storage.get_session_by_token_hash(hash_session_token(raw_cookie)) is not None

    # /me succeeds
    r_me = auth_client.get("/api/v1/auth/me")
    assert r_me.status_code == 200
    assert r_me.json()["username"] == "sre_admin"

    # Logout revokes session and repeated logout is safe
    assert auth_client.post("/api/v1/auth/logout").status_code == 204
    assert auth_client.post("/api/v1/auth/logout").status_code == 204

    # Revoked session rejected
    assert auth_client.get("/api/v1/auth/me").status_code == 401


def test_disabled_account_and_expired_session_rejected(auth_storage, auth_service):
    now = datetime.now(timezone.utc)
    disabled = UserRecord(
        user_id="usr-disabled",
        username="disabled_op",
        password_hash=hash_password("Pass123!"),
        status=UserStatus.DISABLED,
        created_at=now,
        updated_at=now,
    )
    auth_storage.create_user(disabled)

    with pytest.raises(AuthenticationError):
        auth_service.login("disabled_op", "Pass123!")

    auth_service.bootstrap_admin("active_admin", "Pass123!")
    _, token, _ = auth_service.login("active_admin", "Pass123!", now=now)

    with pytest.raises(AuthenticationError):
        auth_service.authenticate_session(token, now=now + timedelta(minutes=61))

    with pytest.raises(AuthenticationError):
        auth_service.authenticate_session("nonexistent-token")


def test_login_rate_limiting(auth_service):
    auth_service.bootstrap_admin("ratelimited", "ValidPass!1")
    for _ in range(3):
        with pytest.raises(AuthenticationError):
            auth_service.login("ratelimited", "WrongPass", ip_address="10.0.0.5")

    with pytest.raises(RateLimitExceededError):
        auth_service.login("ratelimited", "ValidPass!1", ip_address="10.0.0.5")
