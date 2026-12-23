"""Versioned API v1 router registration and health endpoint."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.api.auth import router as auth_router
from app.api.discovery import router as discovery_router
from app.api.graph import router as graph_router
from app.api.incidents import router as incidents_router
from app.api.rca import router as rca_router
from app.api.remediation import router as remediation_router
from app.api.telemetry import router as telemetry_router
from app.api.users import router as users_router
from app.core.config import Settings, get_settings
from app.core.database import InventoryStore, get_inventory_store

api_v1_router = APIRouter()
api_v1_router.include_router(auth_router)
api_v1_router.include_router(discovery_router)
api_v1_router.include_router(graph_router)
api_v1_router.include_router(telemetry_router)
api_v1_router.include_router(incidents_router)
api_v1_router.include_router(rca_router)
api_v1_router.include_router(remediation_router)
api_v1_router.include_router(users_router)


@api_v1_router.get("/health", tags=["health"])
def health_check(
    settings: Settings = Depends(get_settings),
    store: InventoryStore = Depends(get_inventory_store),
) -> dict:
    """Return actual application runtime health and inventory state."""
    return {
        "status": "ok",
        "app": settings.app_name,
        "product": settings.product_identity,
        "version": settings.app_version,
        "environment": settings.environment,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "inventory": {
            "service_count": store.count(),
        },
    }
