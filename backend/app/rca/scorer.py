"""Deterministic, configurable scoring and confidence model for RCA."""

from dataclasses import dataclass
from typing import Dict, List, Set, Tuple

from app.rca.candidates import ConfidenceLevel
from app.rca.models import CorrelatedEvidenceItem


@dataclass(frozen=True)
class ScoringWeights:
    """Configurable dimension weights summing to 100.0."""

    temporal_precedence: float = 20.0
    dependency_relevance: float = 20.0
    metric_anomaly: float = 15.0
    trace_evidence: float = 15.0
    log_evidence: float = 15.0
    health_transition: float = 10.0
    evidence_consistency: float = 5.0


def score_candidate(
    service_id: str,
    service_items: List[CorrelatedEvidenceItem],
    earliest_incident_ts: float,
    affects_downstream: bool,
    weights: ScoringWeights,
) -> Tuple[float, Dict[str, float], ConfidenceLevel, List[str], List[str]]:
    """Compute normalized 0-100 score, breakdown, and confidence for a service."""
    supporting_ids: List[str] = []
    contradicting_ids: List[str] = []
    evidence_types: Set[str] = set()

    has_metric_anomaly = False
    has_trace_error = False
    has_log_error = False
    has_health_failure = False
    has_temporal_precedence = False

    for item in service_items:
        ts = item.timestamp.timestamp()
        if ts <= earliest_incident_ts:
            has_temporal_precedence = True

        if item.evidence_type == "METRIC":
            supporting_ids.append(item.evidence_id)
            evidence_types.add("METRIC")
            has_metric_anomaly = True
        elif item.evidence_type in ("TRACE", "SPAN") and item.severity == "ERROR":
            supporting_ids.append(item.evidence_id)
            evidence_types.add("TRACE")
            has_trace_error = True
        elif item.evidence_type == "LOG" and item.severity in ("ERROR", "CRITICAL"):
            supporting_ids.append(item.evidence_id)
            evidence_types.add("LOG")
            has_log_error = True
        elif item.evidence_type == "HEALTH":
            if item.observed_value in ("UNAVAILABLE", "DEGRADED"):
                supporting_ids.append(item.evidence_id)
                evidence_types.add("HEALTH")
                has_health_failure = True
            elif item.observed_value == "HEALTHY":
                contradicting_ids.append(item.evidence_id)

    breakdown: Dict[str, float] = {
        "temporal_precedence": weights.temporal_precedence if has_temporal_precedence and supporting_ids else 0.0,
        "dependency_relevance": weights.dependency_relevance if affects_downstream else 0.0,
        "metric_anomaly": weights.metric_anomaly if has_metric_anomaly else 0.0,
        "trace_evidence": weights.trace_evidence if has_trace_error else 0.0,
        "log_evidence": weights.log_evidence if has_log_error else 0.0,
        "health_transition": weights.health_transition if has_health_failure else 0.0,
        "evidence_consistency": weights.evidence_consistency if len(evidence_types) >= 2 else 0.0,
    }

    raw_score = sum(breakdown.values()) - (10.0 * len(contradicting_ids))
    score = max(0.0, min(100.0, round(raw_score, 2)))

    # Confidence based on evidence diversity and quantity
    if len(supporting_ids) == 0:
        confidence: ConfidenceLevel = "INCONCLUSIVE"
    elif len(evidence_types) >= 3 and len(supporting_ids) >= 3 and not contradicting_ids:
        confidence = "HIGH"
    elif len(evidence_types) >= 2 and len(supporting_ids) >= 2:
        confidence = "MODERATE"
    else:
        confidence = "LOW"

    return score, breakdown, confidence, supporting_ids, contradicting_ids
