# Chronyx Phase 4.1, H3-M1 — User Identity and Authentication Foundation

**Date:** 2026-12-23  
**Branch:** `backend`  
**Scope:** User identity, Argon2id password hashing, first-admin bootstrap, opaque SQLite sessions, `/auth/login`, `/auth/logout`, `/auth/me`, and `get_current_user` dependency. (Full RBAC and remediation authorization enforcement are deferred to H3-M2 and H3-M3.)

## Architecture & Modules

- `backend/app/auth/models.py`: `UserStatus`, `UserRecord`, `UserPublic` (never exposes `password_hash`), `LoginRequest`, `LoginResponse`, `SessionRecord`.
- `backend/app/auth/password.py`: Argon2id hashing and verification via `argon2-cffi`.
- `backend/app/auth/storage.py`: SQLite WAL `AuthStorage` (`auth_users` and `auth_sessions` tables + indexes; stores SHA-256 `token_hash` of opaque tokens, never raw tokens).
- `backend/app/auth/service.py`: `AuthService` with `bootstrap_admin`, `login` (with sliding-window rate limiting), `logout`, and `authenticate_session`.
- `backend/app/auth/bootstrap.py`: CLI helper (`python -m app.auth.bootstrap`) using `CHRONYX_BOOTSTRAP_ADMIN_USERNAME` / `CHRONYX_BOOTSTRAP_ADMIN_PASSWORD` or interactive prompt; refuses if an admin already exists.
- `backend/app/api/auth.py`: `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, and `get_current_user` dependency.

## Cookie & Environment Configuration

- `AUTH_COOKIE_NAME` (default `chronyx_session`)
- `AUTH_SESSION_TTL_MINUTES` (default `480`)
- `AUTH_COOKIE_SECURE` (default `false` for local HTTP; set `true` in HTTPS production)
- `AUTH_COOKIE_SAMESITE` (default `lax`)
- `AUTH_LOGIN_MAX_ATTEMPTS` (default `5`), `AUTH_LOGIN_WINDOW_SECONDS` (default `300`)

## Test Results

- `cd backend && .venv/bin/pytest -v`: **51 passed, 0 failed** (including 6 new tests in `tests/test_auth.py` and all 45 existing Phase 1–4 tests).
