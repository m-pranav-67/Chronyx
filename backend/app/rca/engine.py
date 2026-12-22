"""Deterministic Root Cause Analysis (RCA) engine."""

from typing import Dict, List, Optional, Set

import networkx as nx

from app.core.database import InventoryStore
from app.graph.builder import build_dependency_graph
from app.incidents.models import Incident
from app.rca.candidates import (
    CandidateClassification,
    PropagationPath,
    RCACandidate,
    RCAInvestigationResult,
)
from app.rca.models import CorrelatedEvidenceItem, EvidenceCollection
from app.rca.scorer import ScoringWeights, score_candidate


class RCAEngine:
    """Deterministic, evidence-driven RCA engine."""

    def __init__(
        self,
        inventory_store: InventoryStore,
        weights: Optional[ScoringWeights] = None,
    ) -> None:
        self.inventory_store = inventory_store
        self.weights = weights or ScoringWeights()

    def analyze(
        self, incident: Incident, evidence: EvidenceCollection
    ) -> RCAInvestigationResult:
        """Analyze correlated evidence and rank root-cause candidates."""
        services = self.inventory_store.get_services()
        graph_result = build_dependency_graph(services)
        graph = graph_result.graph

        # Group evidence by service_id
        by_service: Dict[str, List[CorrelatedEvidenceItem]] = {}
        for item in evidence.items:
            by_service.setdefault(item.service_id, []).append(item)

        earliest_ts = incident.started_at.timestamp()
        affected_set: Set[str] = set(incident.affected_services)

        # Track observed dependency edges
        observed_edges: Set[tuple[str, str]] = set()
        for item in evidence.items:
            if item.evidence_type == "OBSERVED_DEPENDENCY" and " -> " in item.description:
                parts = item.description.split(" -> ")
                src = parts[0].strip()
                tgt = parts[1].split(" ")[0].strip()
                observed_edges.add((src, tgt))

        candidates: List[RCACandidate] = []
        for sid in sorted(evidence.relevant_services):
            svc_items = by_service.get(sid, [])
            # A -> B means A depends on B; so B affects A if A is in ancestors(B)
            dependents = nx.ancestors(graph, sid) if sid in graph else set()
            affects_downstream = bool(dependents & affected_set)

            score, breakdown, confidence, sup_ids, con_ids = score_candidate(
                service_id=sid,
                service_items=svc_items,
                earliest_incident_ts=earliest_ts,
                affects_downstream=affects_downstream,
                weights=self.weights,
            )

            if not sup_ids:
                continue

            # Determine candidate type & classification
            has_unavail = any(
                i.evidence_type == "HEALTH" and i.observed_value == "UNAVAILABLE"
                for i in svc_items
            )
            has_log_err = any(
                i.evidence_type == "LOG" and i.severity in ("ERROR", "CRITICAL")
                for i in svc_items
            )
            cand_type = (
                "service_unavailability"
                if has_unavail
                else "elevated_error_rate"
                if has_log_err
                else "metric_or_latency_anomaly"
            )

            classification: CandidateClassification
            if affects_downstream and score >= 30.0:
                classification = "ROOT_CAUSE"
            elif sid in affected_set and not affects_downstream and score >= 20.0:
                classification = "ROOT_CAUSE" if len(affected_set) == 1 else "IMPACTED_SERVICE"
            elif score >= 15.0:
                classification = "CONTRIBUTING_FACTOR"
            else:
                classification = "CORRELATED_SYMPTOM"

            candidates.append(
                RCACandidate(
                    service_id=sid,
                    candidate_type=cand_type,
                    classification=classification,
                    score=score,
                    confidence=confidence,
                    scoring_breakdown=breakdown,
                    supporting_evidence_ids=sup_ids,
                    contradicting_evidence_ids=con_ids,
                    explanation=f"Service '{sid}' scored {score}/100 ({confidence}) from {len(sup_ids)} supporting evidence item(s).",
                    limitations=list(evidence.missing_data_indicators),
                )
            )

        candidates.sort(key=lambda c: (-c.score, c.service_id))

        primary: Optional[RCACandidate] = None
        if candidates and candidates[0].confidence != "INCONCLUSIVE" and candidates[0].score >= 20.0:
            primary = candidates[0]

        # Build probable propagation paths from primary root cause to affected services
        paths: List[PropagationPath] = []
        if primary is not None and primary.service_id in graph:
            for target_svc in sorted(affected_set):
                if target_svc == primary.service_id or target_svc not in graph:
                    continue
                # In A -> B (A depends on B), path from impacted A to root B is shortest_path(A, B)
                if nx.has_path(graph, target_svc, primary.service_id):
                    dep_chain = nx.shortest_path(graph, target_svc, primary.service_id)
                    # Failure propagates in reverse: root B -> ... -> impacted A
                    prop_order = list(reversed(dep_chain))
                    is_obs = any(
                        (dep_chain[i], dep_chain[i + 1]) in observed_edges
                        for i in range(len(dep_chain) - 1)
                    )
                    paths.append(
                        PropagationPath(
                            source_service=primary.service_id,
                            destination_service=target_svc,
                            ordered_path=prop_order,
                            relationship_type="OBSERVED" if is_obs else "DECLARED_ONLY",
                            evidence_ids=primary.supporting_evidence_ids[:5],
                        )
                    )

        overall_conf = primary.confidence if primary is not None else "INCONCLUSIVE"
        warnings = list(evidence.missing_data_indicators)
        if primary is None:
            warnings.append("Insufficient evidence to establish a primary root cause.")

        return RCAInvestigationResult(
            incident_id=incident.incident_id,
            investigation_window=evidence.window,
            primary_root_cause=primary,
            ranked_candidates=candidates,
            affected_services=incident.affected_services,
            probable_propagation_path=paths,
            supporting_evidence=primary.supporting_evidence_ids if primary else [],
            contradicting_evidence=primary.contradicting_evidence_ids if primary else [],
            overall_confidence=overall_conf,
            investigation_warnings=warnings,
        )
