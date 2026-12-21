"""Graph exporter for converting NetworkX graphs into JSON-serializable models."""

from app.graph.analyzer import get_graph_statistics
from app.graph.models import (
    DependencyGraphResponse,
    GraphBuildResult,
    GraphEdge,
    GraphNode,
)


def export_dependency_graph(result: GraphBuildResult) -> DependencyGraphResponse:
    """Convert a GraphBuildResult into a JSON-serializable DependencyGraphResponse."""
    nodes = [
        GraphNode(
            id=node_id,
            name=attrs.get("name", node_id),
            type=attrs.get("type", "service"),
            status=attrs.get("status", "unknown"),
        )
        for node_id, attrs in result.graph.nodes(data=True)
    ]

    edges = [
        GraphEdge(
            source=source,
            target=target,
            type=attrs.get("type", "depends_on"),
        )
        for source, target, attrs in result.graph.edges(data=True)
    ]

    return DependencyGraphResponse(
        nodes=nodes,
        edges=edges,
        total_nodes=len(nodes),
        total_edges=len(edges),
        cycles=result.cycles,
        missing_dependencies=result.missing_dependencies,
        metadata=get_graph_statistics(result.graph),
    )
