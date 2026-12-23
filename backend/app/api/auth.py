"""Authentication API routes and FastAPI current-user dependency."""

from __future__ import annotations

from functools import lru_cache
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.auth.models import LoginRequest, LoginResponse, UserPublic
from app.auth.service import AuthService, AuthenticationError, RateLimitExceededError
from app.auth.storage import AuthStorage
from app.core.config import get_settings

router = APIRouter(prefix="/auth", tags=["auth"])


@lru_cache(maxsize=1)
def get_auth_storage() -> AuthStorage:
    settings = get_settings()
    return AuthStorage(
        db_path=settings.telemetry_db_path,
        use_wal=settings.telemetry_sqlite_wal,
    )


@lru_cache(maxsize=1)
def get_auth_service() -> AuthService:
    settings = get_settings()
    return AuthService(
        storage=get_auth_storage(),
        session_ttl_minutes=settings.auth_session_ttl_minutes,
        max_login_attempts=settings.auth_login_max_attempts,
        login_window_seconds=settings.auth_login_window_seconds,
    )


def get_current_user(
    request: Request,
    auth_service: AuthService = Depends(get_auth_service),
) -> UserPublic:
    """Resolve the authenticated user from the HttpOnly session cookie."""
    settings = get_settings()
    raw_token: Optional[str] = request.cookies.get(settings.auth_cookie_name)
    try:
        return auth_service.authenticate_session(raw_token)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    """Authenticate user credentials and set an HttpOnly opaque session cookie."""
    settings = get_settings()
    client_ip = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    try:
        user, raw_token, expires_at = auth_service.login(
            username=payload.username,
            password=payload.password,
            user_agent=user_agent,
            ip_address=client_ip,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(exc),
        ) from exc
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc

    response.set_cookie(
        key=settings.auth_cookie_name,
        value=raw_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
        path="/",
        max_age=settings.auth_session_ttl_minutes * 60,
    )
    return LoginResponse(user=user, expires_at=expires_at)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    auth_service: AuthService = Depends(get_auth_service),
) -> None:
    """Revoke the active session and clear the session cookie."""
    settings = get_settings()
    raw_token = request.cookies.get(settings.auth_cookie_name)
    auth_service.logout(raw_token)
    response.delete_cookie(
        key=settings.auth_cookie_name,
        path="/",
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
    )


@router.get("/me", response_model=UserPublic)
def me(current_user: UserPublic = Depends(get_current_user)) -> UserPublic:
    """Return the currently authenticated user's safe identity."""
    return current_user
