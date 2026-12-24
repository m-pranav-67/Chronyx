# Chronyx Phase 4.2, M2.0 — Security Architecture Audit

**Date:** 2026-12-24  
**Branch:** `integration` (`d703360`)

## 1. Authentication & Session Architecture
- **Password Hashing:** Argon2id (`argon2.PasswordHasher()`), never returned in `UserPublic`.
- **Sessions:** `secrets.token_urlsafe(32)` opaque tokens; SHA-256 `token_hash` stored in SQLite WAL `auth_sessions`.
- **Cookies:** `chronyx_session` (`HttpOnly`, `SameSite=Lax`, `Secure` configurable) + `chronyx_csrf` double-submit cookie.
- **Throttling:** Sliding-window per-`ip:username` login rate limiting (`429`).

## 2. Authorization & Remediation Controls
- **RBAC:** `ADMIN`, `OPERATOR`, `APPROVER`, `VIEWER` enforced via `require_permissions(...)` across `discovery`, `graph`, `telemetry`, `incidents`, `rca`, `remediation`, and `users`.
- **Remediation Safety:** Actor identity derived from `current_user.user_id`; self-approval blocked (`409`); payload snapshot hash verified at approval and execution preflight; `SimulationAdapter` default.

## 3. Findings Summary
- **CRITICAL / HIGH:** None.
- **LOW / INFORMATIONAL:** SQLite WAL audit tables are append-only by convention, not cryptographically signed; `remediation.py` has duplicate route registrations with identical `require_permissions(...)` dependencies.
