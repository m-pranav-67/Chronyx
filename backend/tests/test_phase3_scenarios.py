"""Synthetic end-to-end scenario tests (Scenarios A-E) for Phase 3 RCA."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import Settings
from app.core.database import inventory_store
from app.incidents.models import IncidentCreateRequest, IncidentUpdateRequest
from app.incidents.service import IncidentService
from app.incidents.storage import IncidentStorage
from app.rca.engine import RCAEngine
from app.rca.evidence_correlator import EvidenceCorrelator
from app.rca.investigation_storage import InvestigationStorage
from app.rca.orchestrator import RCAOrchestrator
from app.schemas.service import Service, ServiceDependencyRef
from app.telemetry.models import LogRecord, MetricSample, SpanRecord, TraceRecord
from app.telemetry.storage import TelemetryStorage


def _setup_orch(tmp_path: Path):
    db_file = tmp_path / "scenarios.db"
    tel = TelemetryStorage(db_path=db_file, wal_mode=True)
    inc = IncidentStorage(db_path=db_file, wal_mode=True)
    inv = InvestigationStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file))
    inc_svc = IncidentService(inc, inventory_store)
    orch = RCAOrchestrator(
        incident_service=inc_svc,
        evidence_correlator=EvidenceCorrelator(tel, inc, inventory_store, settings),
        rca_engine=RCAEngine(inventory_store),
        investigation_storage=inv,
    )
    return tel, inc_svc, orch


def test_scenario_a_single_service_failure(tmp_path: Path) -> None:
    inventory_store.set_services(
        [
            Service(id="api-gateway", name="Gateway", dependencies=[ServiceDependencyRef(target="auth-svc")]),
            Service(id="auth-svc", name="Auth"),
        ]
    )
    tel, inc_svc, orch = _setup_orch(tmp_path)
    now = datetime.now(timezone.utc)
    inc = inc_svc.create_incident(
        IncidentCreateRequest(title="Gateway 503", severity="CRITICAL", affected_services=["api-gateway"], started_at=now)
    )
    tel.store_metric_samples([MetricSample(id="m1", service_id="auth-svc", metric_name="service.availability", metric_value=0.0, timestamp=now)])
    tel.store_logs([LogRecord(id="l1", service_id="auth-svc", timestamp=now, severity="ERROR", message="Auth crashed")])

    rec = orch.run_investigation(inc.incident_id)
    assert rec.status == "COMPLETED"
    assert rec.rca_result is not None
    assert rec.rca_result.primary_root_cause is not None
    assert rec.rca_result.primary_root_cause.service_id == "auth-svc"
    assert len(rec.rca_result.probable_propagation_path) == 1
    assert rec.rca_result.probable_propagation_path[0].ordered_path == ["auth-svc", "api-gateway"]
    inventory_store.clear()


def test_scenario_b_database_latency(tmp_path: Path) -> None:
    inventory_store.set_services(
        [
            Service(id="orders-api", name="Orders", dependencies=[ServiceDependencyRef(target="orders-db")]),
            Service(id="orders-db", name="Orders DB"),
        ]
    )
    tel, inc_svc, orch = _setup_orch(tmp_path)
    now = datetime.now(timezone.utc)
    inc = inc_svc.create_incident(
        IncidentCreateRequest(title="Orders slow", severity="HIGH", affected_services=["orders-api"], started_at=now)
    )
    tel.store_metric_samples([MetricSample(id="m-db", service_id="orders-db", metric_name="http.request.latency", metric_value=2200.0, unit="ms", timestamp=now - timedelta(seconds=10))])
    tel.store_logs([LogRecord(id="l-db", service_id="orders-db", timestamp=now, severity="ERROR", message="Slow query")])
    tel.store_traces([TraceRecord(trace_id="t-db", root_service_id="orders-api", start_time=now, end_time=now + timedelta(seconds=2), duration_ms=2000.0, status="ERROR", span_count=1)])
    tel.store_spans([SpanRecord(trace_id="t-db", span_id="s-1", service_id="orders-db", operation_name="SELECT", start_time=now, end_time=now + timedelta(seconds=2), duration_ms=2000.0, status="ERROR")])

    rec = orch.run_investigation(inc.incident_id)
    assert rec.rca_result is not None
    assert rec.rca_result.primary_root_cause is not None
    assert rec.rca_result.primary_root_cause.service_id == "orders-db"
    inventory_store.clear()


def test_scenario_c_independent_failures(tmp_path: Path) -> None:
    inventory_store.set_services([Service(id="svc-1", name="S1"), Service(id="svc-2", name="S2")])
    tel, inc_svc, orch = _setup_orch(tmp_path)
    now = datetime.now(timezone.utc)
    inc = inc_svc.create_incident(
        IncidentCreateRequest(title="Two unrelated failures", severity="MEDIUM", affected_services=["svc-1", "svc-2"], started_at=now)
    )
    tel.store_logs([
        LogRecord(id="l1", service_id="svc-1", timestamp=now, severity="ERROR", message="S1 err"),
        LogRecord(id="l2", service_id="svc-2", timestamp=now, severity="ERROR", message="S2 err"),
    ])
    rec = orch.run_investigation(inc.incident_id)
    assert rec.rca_result is not None
    assert rec.rca_result.probable_propagation_path == []
    inventory_store.clear()


def test_scenario_d_insufficient_evidence(tmp_path: Path) -> None:
    inventory_store.set_services([Service(id="svc-x", name="SX")])
    _, inc_svc, orch = _setup_orch(tmp_path)
    now = datetime.now(timezone.utc)
    inc = inc_svc.create_incident(
        IncidentCreateRequest(title="No telemetry", severity="LOW", affected_services=["svc-x"], started_at=now)
    )
    rec = orch.run_investigation(inc.incident_id)
    assert rec.rca_result is not None
    assert rec.rca_result.primary_root_cause is None
    assert rec.rca_result.overall_confidence == "INCONCLUSIVE"
    inventory_store.clear()


def test_scenario_e_recovery_timeline(tmp_path: Path) -> None:
    inventory_store.set_services([Service(id="svc-r", name="SR")])
    _, inc_svc, orch = _setup_orch(tmp_path)
    now = datetime.now(timezone.utc)
    inc = inc_svc.create_incident(
        IncidentCreateRequest(title="Recovered", severity="MEDIUM", affected_services=["svc-r"], started_at=now)
    )
    inc_svc.update_incident(inc.incident_id, IncidentUpdateRequest(status="RESOLVED"))
    rec = orch.run_investigation(inc.incident_id)
    assert rec.status == "COMPLETED"
    tl = inc_svc.get_timeline(inc.incident_id)
    assert any(e.event_type == "status_updated" for e in tl)
    inventory_store.clear()
