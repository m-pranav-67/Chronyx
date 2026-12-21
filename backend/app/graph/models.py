"""Internal data structures for the structural dependency graph."""

from dataclasses import dataclass, field
from typing import Dict, List

import networkx as nx


@dataclass
class GraphBuildResult:
    """Result of building a structural dependency graph from service inventory."""

    graph: nx.DiGraph
    missing_dependencies: Dict[str, List[str]] = field(default_factory=dict)
    cycles: List[List[str]] = field(default_factory=list)
