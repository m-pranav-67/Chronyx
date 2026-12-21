"""Structural dependency graph analyzer.

Note: A dependency graph represents structural relationships only.
It does not establish causal relationships or identify runtime root causes.
"""

from typing import Any, Dict, List

import networkx as nx


def get_direct_dependencies(graph: nx.DiGraph, service_id: str) -> List[str]:
    """Return immediate downstream dependencies of a service."""
    if service_id not in graph:
        return []
    return sorted(graph.successors(service_id))


def get_dependent_services(graph: nx.DiGraph, service_id: str) -> List[str]:
    """Return immediate upstream services that depend on the given service."""
    if service_id not in graph:
        return []
    return sorted(graph.predecessors(service_id))


def get_transitive_dependencies(graph: nx.DiGraph, service_id: str) -> List[str]:
    """Return all reachable downstream dependencies of a service."""
    if service_id not in graph:
        return []
    return sorted(nx.descendants(graph, service_id))


def get_transitive_dependents(graph: nx.DiGraph, service_id: str) -> List[str]:
    """Return all upstream services that transitively depend on the service."""
    if service_id not in graph:
        return []
    return sorted(nx.ancestors(graph, service_id))


def get_isolated_services(graph: nx.DiGraph) -> List[str]:
    """Return service IDs with no incoming or outgoing dependency edges."""
    return sorted(nx.isolates(graph))


def detect_cycles(graph: nx.DiGraph) -> List[List[str]]:
    """Return all simple directed cycles in the dependency graph."""
    return [list(cycle) for cycle in nx.simple_cycles(graph)]


def traverse_dependencies(graph: nx.DiGraph, service_id: str) -> List[str]:
    """Return all reachable downstream dependencies via breadth-first traversal."""
    if service_id not in graph:
        return []
    return [target for _, target in nx.bfs_edges(graph, service_id)]


def get_upstream_downstream(graph: nx.DiGraph, service_id: str) -> Dict[str, List[str]]:
    """Return direct and transitive upstream/downstream relationships for a service."""
    if service_id not in graph:
        return {
            "direct_dependencies": [],
            "transitive_dependencies": [],
            "direct_dependents": [],
            "transitive_dependents": [],
        }
    return {
        "direct_dependencies": get_direct_dependencies(graph, service_id),
        "transitive_dependencies": get_transitive_dependencies(graph, service_id),
        "direct_dependents": get_dependent_services(graph, service_id),
        "transitive_dependents": get_transitive_dependents(graph, service_id),
    }


def get_graph_statistics(graph: nx.DiGraph) -> Dict[str, Any]:
    """Return basic structural statistics for the dependency graph."""
    return {
        "node_count": graph.number_of_nodes(),
        "edge_count": graph.number_of_edges(),
        "isolated_count": len(list(nx.isolates(graph))),
        "is_dag": nx.is_directed_acyclic_graph(graph),
    }
