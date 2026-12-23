"""Dependency graph API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.auth import require_permissions
from app.auth.rbac import Permission

from app.core.database import InventoryStore, get_inventory_store
from app.graph.analyzer import (
    get_isolated_services,
    get_upstream_downstream,
    traverse_dependencies,
)
from app.graph.builder import build_dependency_graph
from app.graph.exporter import export_dependency_graph
from app.graph.models import DependencyGraphResponse
from app.schemas.dependency import ServiceGraphDetailsResponse

router = APIRouter(
    prefix="/graph",
    tags=["graph"],
    dependencies=[Depends(require_permissions(Permission.SERVICES_READ))],
)


@router.get("", response_model=DependencyGraphResponse)
def get_dependency_graph(
    store: InventoryStore = Depends(get_inventory_store),
) -> DependencyGraphResponse:
    """Build and return the structural dependency graph for the current inventory."""
    services = store.get_services()
    result = build_dependency_graph(services)
    return export_dependency_graph(result)


@router.get("/{service_id}", response_model=ServiceGraphDetailsResponse)
def get_service_graph_details(
    service_id: str,
    store: InventoryStore = Depends(get_inventory_store),
) -> ServiceGraphDetailsResponse:
    """Return structural dependency details for a specific service."""
    services = store.get_services()
    if not services:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No service inventory is loaded.",
        )

    result = build_dependency_graph(services)
    if service_id not in result.graph:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Service '{service_id}' not found in dependency graph.",
        )

    node_attrs = result.graph.nodes[service_id]
    isolated = set(get_isolated_services(result.graph))
    relationships = get_upstream_downstream(result.graph, service_id)

    return ServiceGraphDetailsResponse(
        service_id=service_id,
        name=node_attrs.get("name", service_id),
        status=node_attrs.get("status", "unknown"),
        direct_dependencies=relationships["direct_dependencies"],
        transitive_dependencies=relationships["transitive_dependencies"],
        dependent_services=relationships["direct_dependents"],
        transitive_dependents=relationships["transitive_dependents"],
        reachable_dependencies=traverse_dependencies(result.graph, service_id),
        is_isolated=service_id in isolated,
    )
