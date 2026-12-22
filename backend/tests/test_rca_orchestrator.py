"""Tests for Phase 3 Milestone 4 agentic RCA investigation orchestrator."""

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import pytest

from app.core.config import Settings
from app.core.database import inventory_store
from app.incidents.models import IncidentCreateRequest
from app.incidents.service import IncidentNotFoundError, IncidentService
from app.incidents.storage import IncidentStorage
from app.rca.engine import RCAEngine
from app.rca.evidence_correlator import EvidenceCorrelator
from app.rca.investigation_storage import InvestigationStorage
from app.rca.orchestrator import RCAOrchestrator
from app.schemas.service import Service, ServiceDependencyRef
from app.telemetry.models import LogRecord, MetricSample
from app.telemetry.storage import TelemetryStorage


def test_orchestrator_full_workflow_and_persistence(tmp_path: Path) -> None:
    db_file = tmp_path / "orch.db"
    tel_storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    inc_storage = IncidentStorage(db_path=db_file, wal_mode=True)
    inv_storage = InvestigationStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file))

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
    inc_svc = IncidentService(storage=inc_storage, inventory_store=inventory_store)
    incident = inc_svc.create_incident(
        IncidentCreateRequest(
            title="Gateway errors",
            severity="HIGH",
            affected_services=["api-gateway"],
            started_at=now,
        )
    )

    tel_storage.store_metric_samples(
        [
            MetricSample(
                id="m-1",
                service_id="user-db",
                metric_name="http.request.latency",
                metric_value=1800.0,
                unit="ms",
                timestamp=now,
            )
        ]
    )
    tel_storage.store_logs(
        [
            LogRecord(
                id="l-1",
                service_id="user-db",
                timestamp=now,
                severity="ERROR",
                message="DB timeout",
            )
        ]
    )

    orch = RCAOrchestrator(
        incident_service=inc_svc,
        evidence_correlator=EvidenceCorrelator(tel_storage, inc_storage, inventory_store, settings),
        rca_engine=RCAEngine(inventory_store),
        investigation_storage=inv_storage,
    )

    record = orch.run_investigation(incident.incident_id)
    assert record.status == "COMPLETED"
    assert [s.stage_name for s in record.stages] == [
        "triage",
        "telemetry_analysis",
        "trace_analysis",
        "log_analysis",
        "dependency_analysis",
        "rca_synthesis",
    ]
    assert record.rca_result is not None
    assert record.rca_result.primary_root_cause is not None
    assert record.rca_result.primary_root_cause.service_id == "user-db"

    # Reopen storage to verify persistence
    reopened = InvestigationStorage(db_path=db_file, wal_mode=True)
    loaded = reopened.get_investigation(record.investigation_id)
    assert loaded is not None
    assert loaded.status == "COMPLETED"

    # Partial failure handling
    with patch.object(orch.log_agent, "run", side_effect=RuntimeError("log parser crash")):
        partial = orch.run_investigation(incident.incident_id)
        assert partial.status == "PARTIALLY_COMPLETED"
        assert any(s.stage_name == "log_analysis" and s.status == "FAILED" for s in partial.stages)

    # Invalid incident
    with pytest.raises(IncidentNotFoundError):
        orch.run_investigation("inc-does-not-exist")

    inventory_store.clear()
