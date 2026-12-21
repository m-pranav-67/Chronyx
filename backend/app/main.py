"""FastAPI application entrypoint for Chronyx (AstraQ)."""

from contextlib import asynccontextmanager
import logging
from typing import AsyncIterator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_v1_router
from app.core.config import get_settings
from app.core.database import inventory_store
from app.discovery.inventory import normalize_services
from app.discovery.parser import ConfigurationParseError, parse_yaml_file

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Load optional startup service configuration if configured."""
    settings = get_settings()
    if settings.services_config_path:
        try:
            raw_services = parse_yaml_file(settings.services_config_path)
            services = normalize_services(raw_services)
            inventory_store.set_services(services)
            logger.info("Loaded %d services from %s", len(services), settings.services_config_path)
        except ConfigurationParseError as exc:
            logger.warning("Failed to load startup services config: %s", exc)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=f"{settings.app_name} ({settings.product_identity}) API",
        version=settings.app_version,
        description="Chronyx Phase 1 Backend Foundation — Service Discovery & Dependency Graph API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error."},
        )

    application.include_router(api_v1_router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
