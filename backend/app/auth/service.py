"""Authentication service, first-admin bootstrap, and login throttling."""

from __future__ import annotations

import secrets
import time
import uuid
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from app.auth.models import SessionRecord, UserPublic, UserRecord, UserStatus
from app.auth.rbac import Role
from app.auth.password import hash_password, verify_password
from app.auth.storage import AuthStorage, hash_session_token


class AuthenticationError(Exception):
    """Raised on invalid credentials, expired/revoked sessions, or disabled accounts."""


class RateLimitExceededError(Exception):
    """Raised when too many failed login attempts occur in the throttling window."""


class BootstrapConflictError(Exception):
    """Raised when attempting to bootstrap an admin when one already exists."""


class AuthService:
    """Coordinates user authentication, opaque sessions, and admin bootstrap."""

    def __init__(
        self,
        storage: AuthStorage,
        session_ttl_minutes: int = 480,
        max_login_attempts: int = 5,
        login_window_seconds: int = 300,
    ) -> None:
        self.storage = storage
        self.session_ttl_minutes = session_ttl_minutes
        self.max_login_attempts = max_login_attempts
        self.login_window_seconds = login_window_seconds
        self._failed_attempts: Dict[str, List[float]] = defaultdict(list)

    def bootstrap_admin(
        self,
        username: str,
        password: str,
        display_name: Optional[str] = None,
    ) -> UserPublic:
        """Create the initial administrator only if no administrator exists."""
        if self.storage.has_admin_user():
            raise BootstrapConflictError("An administrator account already exists.")

        now = datetime.now(timezone.utc)
        user = UserRecord(
            user_id=f"usr-{uuid.uuid4().hex[:12]}",
            username=username.strip(),
            password_hash=hash_password(password),
            display_name=display_name or username.strip(),
            role=Role.ADMIN,
            is_admin=True,
            status=UserStatus.ACTIVE,
            created_at=now,
            updated_at=now,
        )
        self.storage.create_user(user)
        return UserPublic.from_record(user)

    def _check_rate_limit(self, key: str) -> None:
        now_mono = time.monotonic()
        cutoff = now_mono - self.login_window_seconds
        recent = [t for t in self._failed_attempts[key] if t >= cutoff]
        self._failed_attempts[key] = recent
        if len(recent) >= self.max_login_attempts:
            raise RateLimitExceededError("Too many failed login attempts. Try again later.")

    def _record_failure(self, key: str) -> None:
        self._failed_attempts[key].append(time.monotonic())

    def _clear_failures(self, key: str) -> None:
        self._failed_attempts.pop(key, None)

    def login(
        self,
        username: str,
        password: str,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
        now: Optional[datetime] = None,
    ) -> Tuple[UserPublic, str, datetime]:
        """Verify credentials and issue an opaque server-side session."""
        throttle_key = f"{ip_address or 'local'}:{username.strip()}"
        self._check_rate_limit(throttle_key)

        user = self.storage.get_user_by_username(username.strip())
        if user is None or not verify_password(password, user.password_hash):
            self._record_failure(throttle_key)
            raise AuthenticationError("Invalid username or password.")

        if user.status != UserStatus.ACTIVE:
            self._record_failure(throttle_key)
            raise AuthenticationError("Invalid username or password.")

        self._clear_failures(throttle_key)
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        expires_at = ts + timedelta(minutes=self.session_ttl_minutes)
        raw_token = secrets.token_urlsafe(32)

        session = SessionRecord(
            session_id=f"ses-{uuid.uuid4().hex[:12]}",
            token_hash=hash_session_token(raw_token),
            user_id=user.user_id,
            created_at=ts,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.storage.create_session(session)
        self.storage.update_last_login(user.user_id, ts)
        user.last_login_at = ts
        return UserPublic.from_record(user), raw_token, expires_at

    def logout(self, raw_token: Optional[str], now: Optional[datetime] = None) -> None:
        """Revoke the active session if present; safe on invalid/missing tokens."""
        if not raw_token:
            return
        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        self.storage.revoke_session_by_token_hash(hash_session_token(raw_token), ts)

    def authenticate_session(
        self, raw_token: Optional[str], now: Optional[datetime] = None
    ) -> UserPublic:
        """Validate an opaque session token and return the authenticated user."""
        if not raw_token:
            raise AuthenticationError("Authentication required.")

        session = self.storage.get_session_by_token_hash(hash_session_token(raw_token))
        if session is None:
            raise AuthenticationError("Invalid or expired session.")

        ts = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        if session.revoked_at is not None or session.expires_at <= ts:
            raise AuthenticationError("Invalid or expired session.")

        user = self.storage.get_user_by_id(session.user_id)
        if user is None or user.status != UserStatus.ACTIVE:
            raise AuthenticationError("Invalid or expired session.")

        return UserPublic.from_record(user)
