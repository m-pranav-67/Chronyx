"""Administrative user-management API routes protected by RBAC."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.auth import get_auth_storage, require_permissions
from app.auth.models import UserPublic, UserRecord, UserStatus
from app.auth.password import hash_password
from app.auth.rbac import Permission, Role
from app.auth.storage import AuthStorage

router = APIRouter(prefix="/users", tags=["users"])


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=2, max_length=64)
    password: str = Field(min_length=8, max_length=256)
    display_name: Optional[str] = None
    role: Role = Role.VIEWER


class UpdateUserRequest(BaseModel):
    display_name: Optional[str] = None


class UpdateUserRoleRequest(BaseModel):
    role: Role


class UpdateUserStatusRequest(BaseModel):
    status: UserStatus


@router.get("", response_model=list[UserPublic])
def list_users(
    _: UserPublic = Depends(require_permissions(Permission.USERS_READ)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> list[UserPublic]:
    return [UserPublic.from_record(u) for u in storage.list_users()]


@router.get("/audit/events")
def list_user_audit_events(
    limit: int = 100,
    _: UserPublic = Depends(require_permissions(Permission.AUDIT_READ)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> list[dict]:
    return storage.list_audit_events(limit=min(max(limit, 1), 500))


@router.get("/{user_id}", response_model=UserPublic)
def get_user(
    user_id: str,
    _: UserPublic = Depends(require_permissions(Permission.USERS_READ)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> UserPublic:
    user = storage.get_user_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserPublic.from_record(user)


@router.post("", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: CreateUserRequest,
    actor: UserPublic = Depends(require_permissions(Permission.USERS_MANAGE)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> UserPublic:
    if storage.get_user_by_username(payload.username.strip()) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Username already exists."
        )
    now = datetime.now(timezone.utc)
    record = UserRecord(
        user_id=f"usr-{uuid.uuid4().hex[:12]}",
        username=payload.username.strip(),
        password_hash=hash_password(payload.password),
        display_name=payload.display_name or payload.username.strip(),
        role=payload.role,
        is_admin=payload.role == Role.ADMIN,
        status=UserStatus.ACTIVE,
        created_at=now,
        updated_at=now,
    )
    storage.create_user(record)
    storage.record_audit_event(
        event_id=f"uaud-{uuid.uuid4().hex[:12]}",
        actor_user_id=actor.user_id,
        target_user_id=record.user_id,
        operation="USER_CREATED",
        previous_value=None,
        new_value=f"role={record.role.value},status={record.status.value}",
        timestamp=now,
    )
    return UserPublic.from_record(record)


@router.patch("/{user_id}", response_model=UserPublic)
def update_user(
    user_id: str,
    payload: UpdateUserRequest,
    actor: UserPublic = Depends(require_permissions(Permission.USERS_MANAGE)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> UserPublic:
    updated = storage.update_user_fields(user_id, display_name=payload.display_name)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return UserPublic.from_record(updated)


@router.patch("/{user_id}/role", response_model=UserPublic)
def update_user_role(
    user_id: str,
    payload: UpdateUserRoleRequest,
    actor: UserPublic = Depends(require_permissions(Permission.USERS_MANAGE)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> UserPublic:
    if actor.user_id == user_id and payload.role != actor.role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Users cannot modify their own role.",
        )
    target = storage.get_user_by_id(user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if (
        target.role == Role.ADMIN
        and target.status == UserStatus.ACTIVE
        and payload.role != Role.ADMIN
        and storage.count_active_admins() <= 1
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot remove the last active administrator.",
        )
    now = datetime.now(timezone.utc)
    updated = storage.update_user_fields(user_id, role=payload.role, updated_at=now)
    assert updated is not None
    storage.record_audit_event(
        event_id=f"uaud-{uuid.uuid4().hex[:12]}",
        actor_user_id=actor.user_id,
        target_user_id=user_id,
        operation="ROLE_CHANGED",
        previous_value=target.role.value,
        new_value=payload.role.value,
        timestamp=now,
    )
    return UserPublic.from_record(updated)


@router.patch("/{user_id}/status", response_model=UserPublic)
def update_user_status(
    user_id: str,
    payload: UpdateUserStatusRequest,
    actor: UserPublic = Depends(require_permissions(Permission.USERS_MANAGE)),
    storage: AuthStorage = Depends(get_auth_storage),
) -> UserPublic:
    target = storage.get_user_by_id(user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    if (
        target.role == Role.ADMIN
        and target.status == UserStatus.ACTIVE
        and payload.status == UserStatus.DISABLED
        and storage.count_active_admins() <= 1
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot disable the last active administrator.",
        )
    now = datetime.now(timezone.utc)
    updated = storage.update_user_fields(user_id, status=payload.status, updated_at=now)
    assert updated is not None
    storage.record_audit_event(
        event_id=f"uaud-{uuid.uuid4().hex[:12]}",
        actor_user_id=actor.user_id,
        target_user_id=user_id,
        operation="STATUS_CHANGED",
        previous_value=target.status.value,
        new_value=payload.status.value,
        timestamp=now,
    )
    return UserPublic.from_record(updated)
