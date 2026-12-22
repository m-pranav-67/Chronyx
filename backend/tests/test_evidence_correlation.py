"""Tests for Phase 3 Milestone 2 evidence correlation engine."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.core.config import Settings
from app.core.database import inventory_store
from app.incidents.models import Incident, IncidentCreateRequest
from app.incidents.service import IncidentService
from app.incidents.storage import IncidentStorage
from app.rca.evidence_correlator import EvidenceCorrelator
from app.schemas.service import Service, ServiceDependencyRef
from app.telemetry.models import LogRecord, MetricSample, SpanRecord, TraceRecord
from app.telemetry.storage import TelemetryStorage


def test_evidence_correlation_across_signals_and_limits(tmp_path: Path) -> None:
    db_file = tmp_path / "rca_corr.db"
    tel_storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    inc_storage = IncidentStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file))

    inventory_store.set_services(
        [
            Service(
                id="api-gateway",
                name="API Gateway",
                dependencies=[ServiceDependencyRef(target="user-db")],
            ),
            Service(id="user-db", name="User DB"),
            Service(id="unrelated-svc", name="Unrelated"),
        ]
    )

    now = datetime.now(timezone.utc)
    inc_svc = IncidentService(storage=inc_storage, inventory_store=inventory_store)
    incident = inc_svc.create_incident(
        IncidentCreateRequest(
            title="Gateway latency",
            severity="HIGH",
            affected_services=["api-gateway"],
            started_at=now,
        )
    )

    # Persist metrics, logs, traces/spans within window + 1 unrelated service
    tel_storage.store_metric_samples(
        [
            MetricSample(
                id="m-gw",
                service_id="api-gateway",
                metric_name="http.request.latency",
                metric_value=1500.0,
                unit="ms",
                timestamp=now,
            ),
            MetricSample(
                id="m-unrel",
                service_id="unrelated-svc",
                metric_name="cpu.utilization",
                metric_value=99.0,
                unit="%",
                timestamp=now,
            ),
        ]
    )
    tel_storage.store_logs(
        [
            LogRecord(
                id="l-db",
                service_id="user-db",
                timestamp=now,
                severity="ERROR",
                message="Connection pool exhausted",
                trace_id="t-1",
            )
        ]
    )
    tel_storage.store_traces(
        [
            TraceRecord(
                trace_id="t-1",
                root_service_id="api-gateway",
                start_time=now,
                end_time=now + timedelta(milliseconds=50),
                duration_ms=50.0,
                status="ERROR",
                span_count=1,
            )
        ]
    )
    tel_storage.store_spans(
        [
            SpanRecord(
                trace_id="t-1",
                span_id="s-1",
                service_id="api-gateway",
                operation_name="GET /users",
                start_time=now,
                end_time=now + timedelta(milliseconds=50),
                duration_ms=50.0,
                status="ERROR",
                span_kind="CLIENT",
                attributes={"peer.service": "user-db"},
            )
        ]
    )

    correlator = EvidenceCorrelator(
        telemetry_storage=tel_storage,
        incident_storage=inc_storage,
        inventory_store=inventory_store,
        settings=settings,
    )
    collection = correlator.correlate(incident)

    assert collection.relevant_services == ["api-gateway", "user-db"]
    assert "unrelated-svc" not in collection.relevant_services
    assert collection.counts_by_type.get("METRIC") == 1
    assert collection.counts_by_type.get("LOG") == 1
    assert collection.counts_by_type.get("TRACE") == 1
    assert collection.counts_by_type.get("SPAN") == 1
    assert collection.counts_by_type.get("OBSERVED_DEPENDENCY") == 1
    assert collection.counts_by_type.get("INCIDENT_EVENT") == 1

    # Missing telemetry case
    inc_empty = Incident(
        title="Empty",
        affected_services=["unrelated-svc"],
        started_at=now - timedelta(days=2),
        detected_at=now - timedelta(days=2),
    )
    empty_col = correlator.correlate(inc_empty)
    assert len(empty_col.missing_data_indicators) >= 3

    inventory_store.clear()
