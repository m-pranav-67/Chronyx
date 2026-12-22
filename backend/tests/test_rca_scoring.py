"""Tests for Phase 3 Milestone 3 deterministic RCA scoring engine."""

from datetime import datetime, timedelta, timezone

from app.core.database import inventory_store
from app.incidents.models import Incident
from app.rca.engine import RCAEngine
from app.rca.models import (
    CorrelatedEvidenceItem,
    EvidenceCollection,
    InvestigationWindow,
)
from app.schemas.service import Service, ServiceDependencyRef


def test_dependency_failure_propagation_and_deterministic_ranking() -> None:
    inventory_store.set_services(
        [
            Service(
                id="api-gateway",
                name="API Gateway",
                dependencies=[ServiceDependencyRef(target="user-db")],
            ),
            Service(id="user-db", name="User DB"),
        ]
    )

    now = datetime.now(timezone.utc)
    incident = Incident(
        incident_id="inc-1",
        title="Gateway degraded",
        affected_services=["api-gateway"],
        started_at=now,
        detected_at=now,
    )
    window = InvestigationWindow(
        start_time=now - timedelta(minutes=5),
        end_time=now + timedelta(minutes=5),
    )

    evidence = EvidenceCollection(
        incident_id="inc-1",
        window=window,
        affected_services=["api-gateway"],
        relevant_services=["api-gateway", "user-db"],
        items=[
            CorrelatedEvidenceItem(
                evidence_id="ev-1",
                incident_id="inc-1",
                evidence_type="METRIC",
                service_id="user-db",
                timestamp=now - timedelta(seconds=30),
                source_record_id="m-db",
                description="DB latency 2000ms",
                observed_value=2000.0,
                correlation_reason="Metric anomaly",
            ),
            CorrelatedEvidenceItem(
                evidence_id="ev-2",
                incident_id="inc-1",
                evidence_type="LOG",
                service_id="user-db",
                timestamp=now - timedelta(seconds=20),
                source_record_id="l-db",
                description="Connection pool exhausted",
                severity="ERROR",
                correlation_reason="Log error",
            ),
            CorrelatedEvidenceItem(
                evidence_id="ev-3",
                incident_id="inc-1",
                evidence_type="HEALTH",
                service_id="user-db",
                timestamp=now - timedelta(seconds=10),
                source_record_id="h-db",
                description="UNAVAILABLE",
                observed_value="UNAVAILABLE",
                correlation_reason="Health failure",
            ),
            CorrelatedEvidenceItem(
                evidence_id="ev-4",
                incident_id="inc-1",
                evidence_type="OBSERVED_DEPENDENCY",
                service_id="api-gateway",
                timestamp=now,
                source_record_id="dep-1",
                description="api-gateway -> user-db (OBSERVED)",
                correlation_reason="Observed span",
            ),
        ],
    )

    engine = RCAEngine(inventory_store=inventory_store)
    result1 = engine.analyze(incident, evidence)
    result2 = engine.analyze(incident, evidence)

    assert result1.primary_root_cause is not None
    assert result1.primary_root_cause.service_id == "user-db"
    assert result1.primary_root_cause.classification == "ROOT_CAUSE"
    assert result1.overall_confidence == "HIGH"
    assert result1.primary_root_cause.score == result2.primary_root_cause.score  # deterministic
    assert len(result1.probable_propagation_path) == 1
    assert result1.probable_propagation_path[0].ordered_path == ["user-db", "api-gateway"]
    assert result1.probable_propagation_path[0].relationship_type == "OBSERVED"

    inventory_store.clear()


def test_insufficient_evidence_returns_inconclusive() -> None:
    inventory_store.set_services([Service(id="api-gateway", name="API Gateway")])
    now = datetime.now(timezone.utc)
    incident = Incident(
        incident_id="inc-empty",
        title="No telemetry",
        affected_services=["api-gateway"],
        started_at=now,
        detected_at=now,
    )
    evidence = EvidenceCollection(
        incident_id="inc-empty",
        window=InvestigationWindow(start_time=now, end_time=now),
        affected_services=["api-gateway"],
        relevant_services=["api-gateway"],
        items=[],
        missing_data_indicators=["No metric samples found."],
    )

    engine = RCAEngine(inventory_store=inventory_store)
    result = engine.analyze(incident, evidence)

    assert result.primary_root_cause is None
    assert result.overall_confidence == "INCONCLUSIVE"
    assert len(result.investigation_warnings) >= 1

    inventory_store.clear()
