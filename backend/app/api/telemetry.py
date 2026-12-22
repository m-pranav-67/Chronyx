"""Telemetry ingestion API endpoints (Chronyx JSON protocol)."""

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings
from app.core.database import InventoryStore, get_inventory_store
from app.telemetry.ingestor import IngestionResponse, TelemetryIngestor
from app.telemetry.storage import TelemetryStorage, get_telemetry_storage

router = APIRouter(prefix="/telemetry", tags=["telemetry"])


class MetricsIngestRequest(BaseModel):
    """Chronyx JSON payload for ingesting metric samples."""

    metrics: List[Dict[str, Any]] = Field(..., description="List of metric sample objects")


class TracesIngestRequest(BaseModel):
    """Chronyx JSON payload for ingesting distributed trace spans."""

    spans: List[Dict[str, Any]] = Field(..., description="List of span objects")


class LogsIngestRequest(BaseModel):
    """Chronyx JSON payload for ingesting structured logs."""

    logs: List[Dict[str, Any]] = Field(..., description="List of log objects")


def get_telemetry_ingestor(
    storage: TelemetryStorage = Depends(get_telemetry_storage),
    inventory_store: InventoryStore = Depends(get_inventory_store),
    settings: Settings = Depends(get_settings),
) -> TelemetryIngestor:
    """FastAPI dependency provider for TelemetryIngestor."""
    return TelemetryIngestor(
        storage=storage,
        inventory_store=inventory_store,
        settings=settings,
    )


def _response_with_status(result: IngestionResponse) -> JSONResponse:
    if result.ingestion_status == "failed":
        code = status.HTTP_500_INTERNAL_SERVER_ERROR
    elif result.ingestion_status == "rejected":
        code = status.HTTP_422_UNPROCESSABLE_ENTITY
    elif result.ingestion_status == "partially_accepted":
        code = status.HTTP_207_MULTI_STATUS
    else:
        code = status.HTTP_200_OK
    return JSONResponse(status_code=code, content=result.model_dump(mode="json"))


@router.post("/metrics", response_model=IngestionResponse)
def ingest_metrics(
    payload: MetricsIngestRequest,
    ingestor: TelemetryIngestor = Depends(get_telemetry_ingestor),
) -> JSONResponse:
    """Ingest a batch of Chronyx JSON metric samples."""
    return _response_with_status(ingestor.ingest_metrics(payload.metrics))


@router.post("/traces", response_model=IngestionResponse)
def ingest_traces(
    payload: TracesIngestRequest,
    ingestor: TelemetryIngestor = Depends(get_telemetry_ingestor),
) -> JSONResponse:
    """Ingest a batch of Chronyx JSON distributed trace spans."""
    return _response_with_status(ingestor.ingest_spans(payload.spans))


@router.post("/logs", response_model=IngestionResponse)
def ingest_logs(
    payload: LogsIngestRequest,
    ingestor: TelemetryIngestor = Depends(get_telemetry_ingestor),
) -> JSONResponse:
    """Ingest a batch of Chronyx JSON structured logs."""
    return _response_with_status(ingestor.ingest_logs(payload.logs))
