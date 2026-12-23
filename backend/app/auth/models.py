"""Pydantic v2 models for user identity and server-side sessions."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from app.auth.rbac import Role


class UserStatus(str, Enum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class UserRecord(BaseModel):
    user_id: str
    username: str = Field(min_length=2, max_length=64)
    password_hash: str
    display_name: Optional[str] = None
    role: Role = Role.VIEWER
    is_admin: bool = False
    status: UserStatus = UserStatus.ACTIVE
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None


class UserPublic(BaseModel):
    user_id: str
    username: str
    display_name: Optional[str] = None
    role: Role = Role.VIEWER
    is_admin: bool = False
    status: UserStatus
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime] = None

    @classmethod
    def from_record(cls, record: UserRecord) -> "UserPublic":
        return cls(
            user_id=record.user_id,
            username=record.username,
            display_name=record.display_name,
            role=record.role,
            is_admin=record.is_admin or record.role == Role.ADMIN,
            status=record.status,
            created_at=record.created_at,
            updated_at=record.updated_at,
            last_login_at=record.last_login_at,
        )


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class LoginResponse(BaseModel):
    user: UserPublic
    expires_at: datetime


class SessionRecord(BaseModel):
    session_id: str
    token_hash: str
    user_id: str
    created_at: datetime
    expires_at: datetime
    revoked_at: Optional[datetime] = None
    user_agent: Optional[str] = None
    ip_address: Optional[str] = None
