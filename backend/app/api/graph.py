"""Dependency graph API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import InventoryStore, get_inventory_store
from app.graph.analyzer import (
    get_dependent_services,
    get_direct_dependencies,
    get_isolated_services,
    traverse_dependencies,
)
from app.graph.builder import build_dependency_graph
from app.schemas.dependency import (
    DependencyEdge,
    GraphNodeResponse,
    GraphResponse,
    ServiceGraphDetailsResponse,
)

router = APIRouter(prefix="/graph", tags=["graph"])


@router.get("", response_model=GraphResponse)
def get_dependency_graph(
    store: InventoryStore = Depends(get_inventory_store),
) -> GraphResponse:
    """Build and return the structural dependency graph for the current inventory."""
    services = store.get_services()
    if not services:
        return GraphResponse(nodes=[], edges=[], cycles=[], missing_dependencies={})

    result = build_dependency_graph(services)
    nodes = [
        GraphNodeResponse(
            id=node_id,
            name=attrs.get("name", node_id),
            status=attrs.get("status", "unknown"),
        )
        for node_id, attrs in result.graph.nodes(data=True)
    ]
    edges = [
        DependencyEdge(
            source=source,
            target=target,
            type=attrs.get("type", "depends_on"),
        )
        for source, target, attrs in result.graph.edges(data=True)
    ]

    return GraphResponse(
        nodes=nodes,
        edges=edges,
        cycles=result.cycles,
        missing_dependencies=result.missing_dependencies,
    )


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

    return ServiceGraphDetailsResponse(
        service_id=service_id,
        name=node_attrs.get("name", service_id),
        status=node_attrs.get("status", "unknown"),
        direct_dependencies=get_direct_dependencies(result.graph, service_id),
        dependent_services=get_dependent_services(result.graph, service_id),
        reachable_dependencies=traverse_dependencies(result.graph, service_id),
        is_isolated=service_id in isolated,
    )
