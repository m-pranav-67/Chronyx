"""Service discovery API endpoints."""

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field, ValidationError

from app.core.database import InventoryStore, get_inventory_store
from app.discovery.inventory import normalize_inventory
from app.discovery.parser import ConfigurationParseError, parse_yaml_config
from app.schemas.service import Service

from app.api.auth import require_permissions
from app.auth.rbac import Permission

router = APIRouter(
    prefix="/discovery",
    tags=["discovery"],
    dependencies=[Depends(require_permissions(Permission.SERVICES_READ))],
)


class ParseConfigRequest(BaseModel):
    """JSON body payload for parsing raw YAML service configuration."""

    yaml_content: str


class ParseConfigResponse(BaseModel):
    """Response returned after parsing and storing service configuration."""

    discovered_count: int
    services: List[Service]
    unknown_dependencies: Dict[str, List[str]] = Field(default_factory=dict)


@router.get("/services", response_model=List[Service])
def list_discovered_services(
    store: InventoryStore = Depends(get_inventory_store),
) -> List[Service]:
    """Return the currently discovered service inventory."""
    return store.get_services()


@router.post(
    "/parse",
    response_model=ParseConfigResponse,
    status_code=status.HTTP_200_OK,
)
async def parse_service_configuration(
    request: Request,
    store: InventoryStore = Depends(get_inventory_store),
) -> ParseConfigResponse:
    """Parse an uploaded YAML file or supplied YAML payload into service inventory."""
    content_type = request.headers.get("content-type", "")
    raw_yaml: str | None = None

    if "multipart/form-data" in content_type:
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "read"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Multipart request must include a 'file' field.",
            )
        raw_bytes = await upload.read()
        try:
            raw_yaml = raw_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded configuration file must be valid UTF-8 text.",
            ) from exc
    elif "application/json" in content_type:
        try:
            body = await request.json()
            payload = ParseConfigRequest.model_validate(body)
            raw_yaml = payload.yaml_content
        except (ValueError, ValidationError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="JSON body must contain a valid 'yaml_content' string.",
            ) from exc
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a multipart/form-data YAML file or application/json with 'yaml_content'.",
        )

    try:
        raw_services = parse_yaml_config(raw_yaml)
        inventory = normalize_inventory(raw_services)
    except ConfigurationParseError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    store.set_services(inventory.services)
    return ParseConfigResponse(
        discovered_count=inventory.total_count,
        services=inventory.services,
        unknown_dependencies=inventory.unknown_dependencies,
    )
