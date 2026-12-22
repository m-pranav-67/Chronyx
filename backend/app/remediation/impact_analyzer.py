"""Dependency-aware impact analyzer for remediation actions."""

import networkx as nx

from app.core.database import InventoryStore
from app.graph.analyzer import get_dependent_services
from app.graph.builder import build_dependency_graph
from app.remediation.risk_models import ImpactScope


class ImpactAnalyzer:
    """Computes direct and transitive downstream impact using NetworkX."""

    def __init__(self, inventory_store: InventoryStore) -> None:
        self.inventory_store = inventory_store

    def analyze(self, target_service_id: str) -> ImpactScope:
        """In A -> B (A depends on B), an action on B impacts A and its ancestors."""
        services = self.inventory_store.get_services()
        graph_result = build_dependency_graph(services)
        graph = graph_result.graph

        if target_service_id not in graph:
            return ImpactScope(
                target_service_id=target_service_id,
                direct_dependents=[],
                transitive_dependents=[],
                total_affected_count=1,
            )

        direct = get_dependent_services(graph, target_service_id)
        transitive = sorted(nx.ancestors(graph, target_service_id))
        all_affected = sorted({target_service_id, *transitive})
        return ImpactScope(
            target_service_id=target_service_id,
            direct_dependents=direct,
            transitive_dependents=transitive,
            total_affected_count=len(all_affected),
        )
