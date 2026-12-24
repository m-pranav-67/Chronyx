"""Shared pytest fixtures for Chronyx backend tests."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.api.auth import get_current_user
from app.auth.models import UserPublic, UserStatus
from app.auth.rbac import Role
from app.main import app

_SECURITY_TEST_MODULES = {
    "tests.test_auth",
    "tests.test_rbac",
    "tests.test_remediation_security",
}


@pytest.fixture(autouse=True)
def _default_test_auth(request):
    """Provide an authenticated ADMIN principal for legacy functional tests."""
    if request.module.__name__ in _SECURITY_TEST_MODULES:
        yield
        return

    now = datetime.now(timezone.utc)
    test_admin = UserPublic(
        user_id="usr-test-admin",
        username="test-admin",
        role=Role.ADMIN,
        is_admin=True,
        status=UserStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )
    app.dependency_overrides[get_current_user] = lambda: test_admin
    yield
    app.dependency_overrides.pop(get_current_user, None)
