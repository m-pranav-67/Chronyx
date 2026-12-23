"""CLI helper to bootstrap the first administrator account."""

from __future__ import annotations

import getpass
import os
import sys

from app.auth.service import AuthService, BootstrapConflictError
from app.auth.storage import AuthStorage
from app.core.config import get_settings


def main() -> int:
    settings = get_settings()
    storage = AuthStorage(
        db_path=settings.telemetry_db_path,
        use_wal=settings.telemetry_sqlite_wal,
    )
    service = AuthService(storage=storage)

    username = os.environ.get("CHRONYX_BOOTSTRAP_ADMIN_USERNAME") or input(
        "Admin username: "
    ).strip()
    password = os.environ.get("CHRONYX_BOOTSTRAP_ADMIN_PASSWORD") or getpass.getpass(
        "Admin password: "
    )

    try:
        user = service.bootstrap_admin(username=username, password=password)
        print(f"Bootstrapped initial administrator '{user.username}' ({user.user_id}).")
        return 0
    except BootstrapConflictError as exc:
        print(f"Bootstrap refused: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
