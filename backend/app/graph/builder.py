"""NetworkX directed graph builder for service dependencies."""

from typing import Dict, List, Union

import networkx as nx

from app.graph.models import GraphBuildResult
from app.schemas.service import InventoryResult, Service


class GraphBuildError(ValueError):
    """Raised when a dependency graph cannot be constructed from input."""


def build_dependency_graph(
    inventory: Union[InventoryResult, List[Service]],
) -> GraphBuildResult:
    """Build a directed structural dependency graph from normalized inventory.

    Convention: if service A depends on service B, the directed edge is A -> B.
    - Preserves service id, name, type, and status as node attributes.
    - Prevents duplicate edges.
    - Records unresolved/missing dependency references without fabricating nodes.
    - Detects structural dependency cycles.
    """
    if inventory is None:
        raise GraphBuildError("Inventory must not be None.")

    if isinstance(inventory, InventoryResult):
        services = inventory.services
    elif isinstance(inventory, list):
        services = inventory
    else:
        raise GraphBuildError(
            "Inventory must be an InventoryResult or a list of Service models."
        )

    graph = nx.DiGraph()
    service_ids = {service.id for service in services}
    missing_dependencies: Dict[str, List[str]] = {}

    for service in services:
        graph.add_node(
            service.id,
            name=service.name,
            type=service.type,
            status=service.status,
        )

    for service in services:
        for dep in service.dependencies:
            if dep.target not in service_ids:
                missing_dependencies.setdefault(service.id, [])
                if dep.target not in missing_dependencies[service.id]:
                    missing_dependencies[service.id].append(dep.target)
                continue

            if not graph.has_edge(service.id, dep.target):
                graph.add_edge(service.id, dep.target, type=dep.type)

    cycles = [list(cycle) for cycle in nx.simple_cycles(graph)]

    return GraphBuildResult(
        graph=graph,
        missing_dependencies=missing_dependencies,
        cycles=cycles,
    )
