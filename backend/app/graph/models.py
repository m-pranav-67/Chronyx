"""Graph data structures and Pydantic-compatible response models."""

from dataclasses import dataclass, field
from typing import Any, Dict, List

import networkx as nx
from pydantic import BaseModel, Field


@dataclass
class GraphBuildResult:
    """Internal result of building a structural dependency graph."""

    graph: nx.DiGraph
    missing_dependencies: Dict[str, List[str]] = field(default_factory=dict)
    cycles: List[List[str]] = field(default_factory=list)


class GraphNode(BaseModel):
    """JSON-serializable graph node compatible with React Flow."""

    id: str
    name: str
    type: str = "service"
    status: str = "unknown"


class GraphEdge(BaseModel):
    """JSON-serializable directed dependency edge."""

    source: str
    target: str
    type: str = "depends_on"


class DependencyGraphResponse(BaseModel):
    """JSON-serializable structural dependency graph response."""

    nodes: List[GraphNode] = Field(default_factory=list)
    edges: List[GraphEdge] = Field(default_factory=list)
    total_nodes: int = 0
    total_edges: int = 0
    cycles: List[List[str]] = Field(default_factory=list)
    missing_dependencies: Dict[str, List[str]] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
