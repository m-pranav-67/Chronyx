"""Tests for NetworkX dependency graph builder and analyzer."""

from app.graph.analyzer import (
    get_dependent_services,
    get_direct_dependencies,
    get_graph_statistics,
    get_isolated_services,
    traverse_dependencies,
)
from app.graph.builder import build_dependency_graph
from app.schemas.service import Service, ServiceDependencyRef


def test_build_dependency_graph_and_analyzer() -> None:
    services = [
        Service(
            id="gateway",
            name="API Gateway",
            dependencies=[
                ServiceDependencyRef(target="orders", type="depends_on"),
                ServiceDependencyRef(target="orders", type="depends_on"),  # duplicate
            ],
        ),
        Service(
            id="orders",
            name="Orders Service",
            dependencies=[ServiceDependencyRef(target="db", type="reads_from")],
        ),
        Service(id="db", name="Primary DB"),
        Service(id="worker", name="Isolated Worker"),
    ]

    result = build_dependency_graph(services)
    assert result.cycles == []
    assert result.missing_dependencies == {}
    assert result.graph.number_of_nodes() == 4
    assert result.graph.number_of_edges() == 2

    assert get_direct_dependencies(result.graph, "gateway") == ["orders"]
    assert get_dependent_services(result.graph, "orders") == ["gateway"]
    assert traverse_dependencies(result.graph, "gateway") == ["orders", "db"]
    assert get_isolated_services(result.graph) == ["worker"]

    stats = get_graph_statistics(result.graph)
    assert stats["is_dag"] is True
    assert stats["isolated_count"] == 1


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
    assert len(result.cycles) == 1
    assert set(result.cycles[0]) == {"svc-a", "svc-b"}
