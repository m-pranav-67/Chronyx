"""Comprehensive tests for NetworkX dependency graph builder, analyzer, and exporter."""

import pytest

from app.discovery.inventory import normalize_inventory
from app.discovery.parser import parse_yaml_config
from app.graph.analyzer import (
    detect_cycles,
    get_dependent_services,
    get_direct_dependencies,
    get_graph_statistics,
    get_isolated_services,
    get_transitive_dependencies,
    get_transitive_dependents,
    get_upstream_downstream,
)
from app.graph.builder import GraphBuildError, build_dependency_graph
from app.graph.exporter import export_dependency_graph
from app.schemas.service import InventoryResult, Service, ServiceDependencyRef


def test_empty_graph() -> None:
    inventory = InventoryResult(services=[], total_count=0, unknown_dependencies={})
    result = build_dependency_graph(inventory)
    exported = export_dependency_graph(result)

    assert exported.nodes == []
    assert exported.edges == []
    assert exported.total_nodes == 0
    assert exported.total_edges == 0
    assert exported.cycles == []
    assert exported.missing_dependencies == {}


def test_single_service_is_isolated() -> None:
    inventory = InventoryResult(
        services=[Service(id="solo", name="Solo Service", type="worker")],
        total_count=1,
    )
    result = build_dependency_graph(inventory)
    assert result.graph.number_of_nodes() == 1
    assert result.graph.number_of_edges() == 0
    assert get_isolated_services(result.graph) == ["solo"]


def test_multiple_services_edge_direction_and_duplicates() -> None:
    yaml_text = """
services:
  - id: gateway
    name: API Gateway
    type: gateway
    dependencies:
      - orders
      - orders
      - target: auth
        type: authenticates_with
  - id: orders
    name: Orders Service
    type: backend
    dependencies:
      - db
  - id: auth
    name: Auth Service
    type: backend
    dependencies:
      - db
  - id: db
    name: Primary DB
    type: database
  - id: worker
    name: Isolated Worker
    type: worker
"""
    inventory = normalize_inventory(parse_yaml_config(yaml_text))
    result = build_dependency_graph(inventory)

    # Edge convention: A depends on B => A -> B
    assert result.graph.has_edge("gateway", "orders")
    assert not result.graph.has_edge("orders", "gateway")
    assert result.graph.number_of_edges() == 4  # duplicate gateway->orders prevented

    assert get_direct_dependencies(result.graph, "gateway") == ["auth", "orders"]
    assert get_transitive_dependencies(result.graph, "gateway") == ["auth", "db", "orders"]
    assert get_dependent_services(result.graph, "db") == ["auth", "orders"]
    assert get_transitive_dependents(result.graph, "db") == ["auth", "gateway", "orders"]
    assert get_isolated_services(result.graph) == ["worker"]

    rel = get_upstream_downstream(result.graph, "orders")
    assert rel == {
        "direct_dependencies": ["db"],
        "transitive_dependencies": ["db"],
        "direct_dependents": ["gateway"],
        "transitive_dependents": ["gateway"],
    }

    stats = get_graph_statistics(result.graph)
    assert stats == {
        "node_count": 5,
        "edge_count": 4,
        "isolated_count": 1,
        "is_dag": True,
    }


def test_missing_dependency_and_cycle_detection() -> None:
    services = [
        Service(
            id="svc-a",
            name="Service A",
            dependencies=[
                ServiceDependencyRef(target="svc-b"),
                ServiceDependencyRef(target="non-existent"),
            ],
        ),
        Service(
            id="svc-b",
            name="Service B",
            dependencies=[ServiceDependencyRef(target="svc-a")],
        ),
    ]

    result = build_dependency_graph(services)
    assert result.missing_dependencies == {"svc-a": ["non-existent"]}
    assert "non-existent" not in result.graph
    cycles = detect_cycles(result.graph)
    assert len(cycles) == 1
    assert set(cycles[0]) == {"svc-a", "svc-b"}
    assert get_graph_statistics(result.graph)["is_dag"] is False


def test_unknown_service_id_handling() -> None:
    result = build_dependency_graph([])
    assert get_direct_dependencies(result.graph, "unknown") == []
    assert get_dependent_services(result.graph, "unknown") == []
    assert get_transitive_dependencies(result.graph, "unknown") == []
    assert get_transitive_dependents(result.graph, "unknown") == []
    assert get_upstream_downstream(result.graph, "unknown") == {
        "direct_dependencies": [],
        "transitive_dependencies": [],
        "direct_dependents": [],
        "transitive_dependents": [],
    }


def test_graph_serialization_and_invalid_input() -> None:
    inventory = InventoryResult(
        services=[
            Service(
                id="web",
                name="Web",
                type="frontend",
                dependencies=[ServiceDependencyRef(target="api")],
            ),
            Service(id="api", name="API", type="backend"),
        ],
        total_count=2,
    )
    exported = export_dependency_graph(build_dependency_graph(inventory))
    payload = exported.model_dump()

    assert payload["total_nodes"] == 2
    assert payload["total_edges"] == 1
    assert payload["nodes"][0]["type"] in {"frontend", "backend"}
    assert payload["edges"] == [{"source": "web", "target": "api", "type": "depends_on"}]

    with pytest.raises(GraphBuildError):
        build_dependency_graph(None)  # type: ignore[arg-type]
