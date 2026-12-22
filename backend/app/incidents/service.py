"""Incident management business logic service."""

from datetime import datetime, timezone
from typing import List, Optional, Tuple

from app.core.database import InventoryStore
from app.incidents.models import (
    ALLOWED_STATUS_TRANSITIONS,
    Incident,
    IncidentCreateRequest,
    IncidentTimelineEvent,
    IncidentUpdateRequest,
)
from app.incidents.storage import IncidentStorage


class IncidentNotFoundError(LookupError):
    """Raised when an incident ID does not exist."""


class InvalidIncidentOperationError(ValueError):
    """Raised when incident validation or status transition fails."""


class IncidentService:
    """Manages incident lifecycle, validation, and timeline recording."""

    def __init__(self, storage: IncidentStorage, inventory_store: InventoryStore) -> None:
        self.storage = storage
        self.inventory_store = inventory_store

    def _validate_services(self, service_ids: List[str]) -> None:
        for sid in service_ids:
            if self.inventory_store.get_service(sid) is None:
                raise InvalidIncidentOperationError(
                    f"Service '{sid}' is not registered in the discovered inventory."
                )

    def create_incident(self, payload: IncidentCreateRequest) -> Incident:
        """Create and persist a new incident."""
        self._validate_services(payload.affected_services)
        now = datetime.now(timezone.utc)
        incident = Incident(
            title=payload.title,
            description=payload.description,
            severity=payload.severity,
            status="OPEN",
            affected_services=payload.affected_services,
            trigger_source=payload.trigger_source,
            started_at=payload.started_at or now,
            detected_at=now,
            updated_at=now,
            evidence_refs=payload.evidence_refs,
            metadata=payload.metadata,
        )
        self.storage.save_incident(incident)
        self.storage.add_timeline_event(
            IncidentTimelineEvent(
                incident_id=incident.incident_id,
                timestamp=now,
                event_type="incident_created",
                description=f"Incident created: {incident.title}",
                source_ref=f"incident:{incident.incident_id}",
                service_id=incident.affected_services[0],
            )
        )
        return incident

    def get_incident(self, incident_id: str) -> Incident:
        """Retrieve an incident or raise IncidentNotFoundError."""
        inc = self.storage.get_incident(incident_id)
        if inc is None:
            raise IncidentNotFoundError(f"Incident '{incident_id}' not found.")
        return inc

    def list_incidents(
        self,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[Incident], bool]:
        """List incidents with bounded pagination."""
        return self.storage.list_incidents(
            status=status, severity=severity, limit=limit, offset=offset
        )

    def update_incident(self, incident_id: str, payload: IncidentUpdateRequest) -> Incident:
        """Update incident fields and enforce valid status transitions."""
        inc = self.get_incident(incident_id)
        now = datetime.now(timezone.utc)

        if payload.affected_services is not None:
            if not payload.affected_services:
                raise InvalidIncidentOperationError("affected_services cannot be empty.")
            self._validate_services(payload.affected_services)
            inc.affected_services = payload.affected_services

        if payload.status is not None and payload.status != inc.status:
            allowed = ALLOWED_STATUS_TRANSITIONS.get(inc.status, set())
            if payload.status not in allowed:
                raise InvalidIncidentOperationError(
                    f"Invalid status transition from '{inc.status}' to '{payload.status}'."
                )
            old_status = inc.status
            inc.status = payload.status
            if payload.status == "RESOLVED":
                inc.resolved_at = now
            elif old_status == "RESOLVED" and payload.status == "OPEN":
                inc.resolved_at = None
            self.storage.add_timeline_event(
                IncidentTimelineEvent(
                    incident_id=inc.incident_id,
                    timestamp=now,
                    event_type="status_updated",
                    description=f"Status changed from {old_status} to {payload.status}.",
                    source_ref=f"incident:{inc.incident_id}",
                )
            )

        if payload.title is not None:
            inc.title = payload.title
        if payload.description is not None:
            inc.description = payload.description
        if payload.severity is not None:
            inc.severity = payload.severity
        if payload.evidence_refs is not None:
            inc.evidence_refs = payload.evidence_refs
        if payload.metadata is not None:
            inc.metadata = payload.metadata

        inc.updated_at = now
        self.storage.save_incident(inc)
        return inc

    def get_timeline(self, incident_id: str) -> List[IncidentTimelineEvent]:
        """Return chronological timeline events for an incident."""
        self.get_incident(incident_id)
        return self.storage.get_timeline(incident_id)
