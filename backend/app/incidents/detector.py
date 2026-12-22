"""Deterministic incident detector using RuntimeHealthEvaluator."""

from datetime import datetime, timezone
from typing import List, Optional

from app.incidents.models import Incident, IncidentSeverity, IncidentTimelineEvent
from app.incidents.storage import IncidentStorage
from app.telemetry.health_evaluator import RuntimeHealthEvaluator


class IncidentDetector:
    """Detects incidents from real runtime health evaluations with deduplication."""

    def __init__(
        self,
        incident_storage: IncidentStorage,
        health_evaluator: RuntimeHealthEvaluator,
    ) -> None:
        self.incident_storage = incident_storage
        self.health_evaluator = health_evaluator

    def detect(self, now: Optional[datetime] = None) -> List[Incident]:
        """Evaluate runtime health and create or update incidents for failures.

        - UNKNOWN and HEALTHY services never generate incidents.
        - UNAVAILABLE -> CRITICAL severity.
        - DEGRADED -> HIGH severity.
        - Deduplicates against active (non-resolved) incidents for the same service.
        """
        eval_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        evaluations = self.health_evaluator.evaluate_all(now=eval_time)
        affected_incidents: List[Incident] = []

        for ev in evaluations:
            if ev.status not in ("UNAVAILABLE", "DEGRADED"):
                continue

            severity: IncidentSeverity = "CRITICAL" if ev.status == "UNAVAILABLE" else "HIGH"
            evidence_refs = [
                item.record_id for item in ev.evidence if item.record_id is not None
            ]

            existing = self.incident_storage.find_active_incident_for_service(ev.service_id)
            if existing is not None:
                merged_refs = list(dict.fromkeys(existing.evidence_refs + evidence_refs))
                existing.evidence_refs = merged_refs
                existing.updated_at = eval_time
                if severity == "CRITICAL" and existing.severity != "CRITICAL":
                    existing.severity = "CRITICAL"
                self.incident_storage.save_incident(existing)
                self.incident_storage.add_timeline_event(
                    IncidentTimelineEvent(
                        incident_id=existing.incident_id,
                        timestamp=eval_time,
                        event_type="health_reobserved",
                        description=f"Service '{ev.service_id}' remains {ev.status}: {ev.reason}",
                        source_ref=f"health_eval:{ev.service_id}",
                        service_id=ev.service_id,
                    )
                )
                affected_incidents.append(existing)
                continue

            incident = Incident(
                title=f"Service {ev.service_id} is {ev.status}",
                description=ev.reason,
                severity=severity,
                status="OPEN",
                affected_services=[ev.service_id],
                trigger_source="runtime_health_detector",
                started_at=ev.last_observed_at or eval_time,
                detected_at=eval_time,
                updated_at=eval_time,
                evidence_refs=evidence_refs,
                metadata={"evaluation_status": ev.status},
            )
            self.incident_storage.save_incident(incident)
            self.incident_storage.add_timeline_event(
                IncidentTimelineEvent(
                    incident_id=incident.incident_id,
                    timestamp=eval_time,
                    event_type="incident_detected",
                    description=f"Detected {ev.status} state for '{ev.service_id}': {ev.reason}",
                    source_ref=f"health_eval:{ev.service_id}",
                    service_id=ev.service_id,
                )
            )
            affected_incidents.append(incident)

        return affected_incidents
