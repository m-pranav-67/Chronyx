"""SQLite WAL persistence for users and opaque server-side sessions."""

from __future__ import annotations

import hashlib
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.auth.models import SessionRecord, UserRecord, UserStatus


def hash_session_token(raw_token: str) -> str:
    """Return a SHA-256 hex digest of an opaque session token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    dt = datetime.fromisoformat(value)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class AuthStorage:
    """SQLite persistence for authentication users and sessions."""

    def __init__(self, db_path: str = "data/chronyx_telemetry.db", use_wal: bool = True) -> None:
        self.db_path = db_path
        self.use_wal = use_wal
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        if self.use_wal:
            conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_users (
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
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    session_id TEXT PRIMARY KEY,
                    token_hash TEXT NOT NULL UNIQUE,
                    user_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    revoked_at TEXT,
                    user_agent TEXT,
                    ip_address TEXT,
                    FOREIGN KEY (user_id) REFERENCES auth_users(user_id) ON DELETE CASCADE
                );
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_auth_users_username ON auth_users(username);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_auth_sessions_token_hash ON auth_sessions(token_hash);"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_auth_sessions_user_id ON auth_sessions(user_id);"
            )

    def create_user(self, user: UserRecord) -> UserRecord:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO auth_users (
                    user_id, username, password_hash, display_name,
                    is_admin, status, created_at, updated_at, last_login_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user.user_id,
                    user.username,
                    user.password_hash,
                    user.display_name,
                    1 if user.is_admin else 0,
                    user.status.value,
                    user.created_at.astimezone(timezone.utc).isoformat(),
                    user.updated_at.astimezone(timezone.utc).isoformat(),
                    user.last_login_at.astimezone(timezone.utc).isoformat()
                    if user.last_login_at
                    else None,
                ),
            )
        return user

    def get_user_by_username(self, username: str) -> Optional[UserRecord]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM auth_users WHERE username = ?", (username,)
            ).fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[UserRecord]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM auth_users WHERE user_id = ?", (user_id,)
            ).fetchone()
        return self._row_to_user(row) if row else None

    def has_admin_user(self) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM auth_users WHERE is_admin = 1 LIMIT 1"
            ).fetchone()
        return row is not None

    def update_last_login(self, user_id: str, login_at: datetime) -> None:
        iso = login_at.astimezone(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                "UPDATE auth_users SET last_login_at = ?, updated_at = ? WHERE user_id = ?",
                (iso, iso, user_id),
            )

    def create_session(self, session: SessionRecord) -> SessionRecord:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO auth_sessions (
                    session_id, token_hash, user_id, created_at, expires_at,
                    revoked_at, user_agent, ip_address
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session.session_id,
                    session.token_hash,
                    session.user_id,
                    session.created_at.astimezone(timezone.utc).isoformat(),
                    session.expires_at.astimezone(timezone.utc).isoformat(),
                    session.revoked_at.astimezone(timezone.utc).isoformat()
                    if session.revoked_at
                    else None,
                    session.user_agent,
                    session.ip_address,
                ),
            )
        return session

    def get_session_by_token_hash(self, token_hash: str) -> Optional[SessionRecord]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM auth_sessions WHERE token_hash = ?", (token_hash,)
            ).fetchone()
        return self._row_to_session(row) if row else None

    def revoke_session_by_token_hash(self, token_hash: str, revoked_at: datetime) -> bool:
        iso = revoked_at.astimezone(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE auth_sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL",
                (iso, token_hash),
            )
            return cur.rowcount > 0

    @staticmethod
    def _row_to_user(row: sqlite3.Row) -> UserRecord:
        return UserRecord(
            user_id=row["user_id"],
            username=row["username"],
            password_hash=row["password_hash"],
            display_name=row["display_name"],
            is_admin=bool(row["is_admin"]),
            status=UserStatus(row["status"]),
            created_at=_parse_dt(row["created_at"]) or datetime.now(timezone.utc),
            updated_at=_parse_dt(row["updated_at"]) or datetime.now(timezone.utc),
            last_login_at=_parse_dt(row["last_login_at"]),
        )

    @staticmethod
    def _row_to_session(row: sqlite3.Row) -> SessionRecord:
        return SessionRecord(
            session_id=row["session_id"],
            token_hash=row["token_hash"],
            user_id=row["user_id"],
            created_at=_parse_dt(row["created_at"]) or datetime.now(timezone.utc),
            expires_at=_parse_dt(row["expires_at"]) or datetime.now(timezone.utc),
            revoked_at=_parse_dt(row["revoked_at"]),
            user_agent=row["user_agent"],
            ip_address=row["ip_address"],
        )
