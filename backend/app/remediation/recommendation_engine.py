"""Deterministic, evidence-backed remediation recommendation engine."""

from datetime import datetime, timezone
from typing import List

from app.incidents.models import Incident
from app.rca.investigation_models import InvestigationRecord
from app.remediation.models import (
    ActionCategory,
    RecommendationCollection,
    RemediationRecommendation,
    Reversibility,
)
from app.remediation.recommendation_storage import RecommendationStorage


class RecommendationEngine:
    """Generates evidence-backed remediation recommendations from RCA results."""

    def __init__(self, storage: RecommendationStorage) -> None:
        self.storage = storage

    def generate(
        self, incident: Incident, investigation: InvestigationRecord
    ) -> RecommendationCollection:
        """Generate and persist deterministic recommendations for an investigation."""
        rca = investigation.rca_result
        warnings: List[str] = []
        missing_indicators: List[str] = []
        recs: List[RemediationRecommendation] = []

        if rca is None or rca.overall_confidence == "INCONCLUSIVE" or not rca.ranked_candidates:
            missing_indicators.append("RCA result is inconclusive or has no ranked candidates.")
            rec = self._create_or_reuse(
                incident_id=incident.incident_id,
                investigation_id=investigation.investigation_id,
                target_service_id=incident.affected_services[0],
                action_category="MANUAL_INVESTIGATION",
                title=f"Manual investigation required for {incident.affected_services[0]}",
                description="RCA evidence is insufficient or inconclusive; manual engineering triage is required.",
                supporting_evidence_ids=incident.evidence_refs or [incident.incident_id],
                expected_outcome="Engineer identifies root cause from host/service diagnostics.",
                preconditions=["Access to service logs and runtime host"],
                potential_side_effects=["None (read-only investigation)"],
                confidence="INCONCLUSIVE",
                reversibility="REVERSIBLE",
            )
            recs.append(rec)
        else:
            for cand in rca.ranked_candidates[:3]:
                if not cand.supporting_evidence_ids:
                    continue

                action: ActionCategory
                reversibility: Reversibility
                title: str
                desc: str
                outcome: str
                preconditions: List[str]
                side_effects: List[str]

                if cand.candidate_type == "service_unavailability":
                    action = "SERVICE_RESTART"
                    reversibility = "REVERSIBLE"
                    title = f"Restart unavailable service {cand.service_id}"
                    desc = f"Service '{cand.service_id}' is unavailable ({cand.explanation})."
                    outcome = "Service process restarts and resumes healthy request handling."
                    preconditions = ["Confirm no ongoing deployment", "Verify downstream dependencies"]
                    side_effects = ["Brief connection interruption during restart", "In-flight requests may fail"]
                elif cand.classification == "ROOT_CAUSE" and len(rca.probable_propagation_path) > 0:
                    action = "DEPENDENCY_INVESTIGATION"
                    reversibility = "REVERSIBLE"
                    title = f"Investigate failing dependency {cand.service_id}"
                    desc = f"Downstream services are impacted by '{cand.service_id}' ({cand.explanation})."
                    outcome = "Identify and resolve degradation in upstream dependency."
                    preconditions = ["Inspect dependency health and recent changes"]
                    side_effects = ["None (diagnostic action)"]
                else:
                    action = "MANUAL_INVESTIGATION"
                    reversibility = "REVERSIBLE"
                    title = f"Investigate anomaly on {cand.service_id}"
                    desc = f"Candidate '{cand.service_id}' scored {cand.score}/100 ({cand.confidence})."
                    outcome = "Engineer validates root cause and selects targeted mitigation."
                    preconditions = ["Review correlated metrics, traces, and logs"]
                    side_effects = ["None (diagnostic action)"]

                rec = self._create_or_reuse(
                    incident_id=incident.incident_id,
                    investigation_id=investigation.investigation_id,
                    target_service_id=cand.service_id,
                    action_category=action,
                    title=title,
                    description=desc,
                    supporting_evidence_ids=cand.supporting_evidence_ids,
                    expected_outcome=outcome,
                    preconditions=preconditions,
                    potential_side_effects=side_effects,
                    confidence=cand.confidence,
                    reversibility=reversibility,
                )
                recs.append(rec)

        return RecommendationCollection(
            incident_id=incident.incident_id,
            investigation_id=investigation.investigation_id,
            recommendations=recs,
            total_count=len(recs),
            generated_at=datetime.now(timezone.utc),
            warnings=warnings,
            missing_evidence_indicators=missing_indicators,
        )

    def _create_or_reuse(
        self,
        incident_id: str,
        investigation_id: str,
        target_service_id: str,
        action_category: ActionCategory,
        title: str,
        description: str,
        supporting_evidence_ids: List[str],
        expected_outcome: str,
        preconditions: List[str],
        potential_side_effects: List[str],
        confidence: str,
        reversibility: Reversibility,
    ) -> RemediationRecommendation:
        existing = self.storage.find_existing(incident_id, target_service_id, action_category)
        if existing is not None:
            existing.supporting_evidence_ids = list(
                dict.fromkeys(existing.supporting_evidence_ids + supporting_evidence_ids)
            )
            existing.updated_at = datetime.now(timezone.utc)
            self.storage.save_recommendation(existing)
            return existing

        rec = RemediationRecommendation(
            incident_id=incident_id,
            investigation_id=investigation_id,
            target_service_id=target_service_id,
            action_category=action_category,
            title=title,
            description=description,
            supporting_evidence_ids=supporting_evidence_ids,
            expected_outcome=expected_outcome,
            preconditions=preconditions,
            potential_side_effects=potential_side_effects,
            confidence=confidence,  # type: ignore[arg-type]
            reversibility=reversibility,
        )
        self.storage.save_recommendation(rec)
        return rec
