"""Deterministic evidence correlation engine for Chronyx Phase 3."""

from datetime import timedelta
from typing import Dict, List, Set, Tuple

from app.core.config import Settings
from app.core.database import InventoryStore
from app.graph.analyzer import get_dependent_services, get_direct_dependencies
from app.graph.builder import build_dependency_graph
from app.incidents.models import Incident
from app.incidents.storage import IncidentStorage
from app.rca.models import (
    CorrelatedEvidenceItem,
    EvidenceCollection,
    InvestigationWindow,
)
from app.telemetry.dependency_correlator import RuntimeDependencyCorrelator
from app.telemetry.storage import TelemetryStorage


class EvidenceCorrelator:
    """Correlates metrics, logs, traces, health, and dependencies for an incident."""

    def __init__(
        self,
        telemetry_storage: TelemetryStorage,
        incident_storage: IncidentStorage,
        inventory_store: InventoryStore,
        settings: Settings,
    ) -> None:
        self.telemetry_storage = telemetry_storage
        self.incident_storage = incident_storage
        self.inventory_store = inventory_store
        self.settings = settings

    def correlate(
        self,
        incident: Incident,
        window_before_seconds: int = 300,
        window_after_seconds: int = 300,
        max_items: int = 500,
    ) -> EvidenceCollection:
        """Collect and deduplicate traceable evidence within the incident window."""
        start_time = incident.started_at - timedelta(seconds=window_before_seconds)
        end_time = incident.detected_at + timedelta(seconds=window_after_seconds)
        window = InvestigationWindow(start_time=start_time, end_time=end_time)

        # Expand relevant services using declared dependency graph neighbors
        services = self.inventory_store.get_services()
        graph_result = build_dependency_graph(services)
        relevant: Set[str] = set(incident.affected_services)
        for sid in incident.affected_services:
            if sid in graph_result.graph:
                relevant.update(get_direct_dependencies(graph_result.graph, sid))
                relevant.update(get_dependent_services(graph_result.graph, sid))
        relevant_services = sorted(relevant)

        items: List[CorrelatedEvidenceItem] = []
        seen_keys: Set[Tuple[str, str]] = set()
        missing_data: List[str] = []

        def _add(item: CorrelatedEvidenceItem) -> None:
            key = (item.evidence_type, item.source_record_id)
            if key in seen_keys or len(items) >= max_items:
                return
            seen_keys.add(key)
            items.append(item)

        # 1. Incident timeline events
        timeline = self.incident_storage.get_timeline(incident.incident_id, limit=100)
        for evt in timeline:
            _add(
                CorrelatedEvidenceItem(
                    incident_id=incident.incident_id,
                    evidence_type="INCIDENT_EVENT",
                    service_id=evt.service_id or incident.affected_services[0],
                    timestamp=evt.timestamp,
                    source_record_id=evt.event_id,
                    description=evt.description,
                    severity=incident.severity,
                    correlation_reason="Incident lifecycle event",
                    reliability="HIGH",
                )
            )

        # 2. Per-service metrics, logs, traces, health
        metric_count = 0
        log_count = 0
        trace_count = 0
        health_count = 0

        for sid in relevant_services:
            # Metrics
            metrics, _ = self.telemetry_storage.query_metrics(
                service_id=sid, start_time=start_time, end_time=end_time, limit=100
            )
            metric_count += len(metrics)
            for m in metrics:
                _add(
                    CorrelatedEvidenceItem(
                        incident_id=incident.incident_id,
                        evidence_type="METRIC",
                        service_id=sid,
                        timestamp=m.timestamp,
                        source_record_id=m.id,
                        description=f"Metric {m.metric_name}={m.metric_value}{m.unit}",
                        observed_value=m.metric_value,
                        severity="INFO",
                        correlation_reason="Metric observed within investigation window",
                        reliability="HIGH",
                        metadata={"metric_name": m.metric_name, "unit": m.unit},
                    )
                )

            # Logs (prioritize ERROR/WARNING)
            logs, _ = self.telemetry_storage.query_logs(
                service_id=sid, start_time=start_time, end_time=end_time, limit=100
            )
            log_count += len(logs)
            for lg in logs:
                _add(
                    CorrelatedEvidenceItem(
                        incident_id=incident.incident_id,
                        evidence_type="LOG",
                        service_id=sid,
                        timestamp=lg.timestamp,
                        source_record_id=lg.id,
                        description=lg.message,
                        severity=lg.severity,
                        correlation_reason="Log recorded within investigation window",
                        reliability="HIGH" if lg.trace_id else "MEDIUM",
                        metadata={"trace_id": lg.trace_id, "span_id": lg.span_id},
                    )
                )

            # Traces & spans
            traces, _ = self.telemetry_storage.query_traces(
                service_id=sid, start_time=start_time, end_time=end_time, limit=50
            )
            trace_count += len(traces)
            for tr in traces:
                _add(
                    CorrelatedEvidenceItem(
                        incident_id=incident.incident_id,
                        evidence_type="TRACE",
                        service_id=sid,
                        timestamp=tr.start_time,
                        source_record_id=tr.trace_id,
                        description=f"Trace {tr.trace_id} status={tr.status} duration={tr.duration_ms}ms",
                        observed_value=tr.duration_ms,
                        severity="ERROR" if tr.status == "ERROR" else "INFO",
                        correlation_reason="Trace involving relevant service in window",
                        reliability="HIGH",
                    )
                )
                spans = self.telemetry_storage.get_spans_by_trace(tr.trace_id, limit=50)
                for sp in spans:
                    _add(
                        CorrelatedEvidenceItem(
                            incident_id=incident.incident_id,
                            evidence_type="SPAN",
                            service_id=sp.service_id,
                            timestamp=sp.start_time,
                            source_record_id=f"{sp.trace_id}:{sp.span_id}",
                            description=f"Span {sp.operation_name} ({sp.status})",
                            observed_value=sp.duration_ms,
                            severity="ERROR" if sp.status == "ERROR" else "INFO",
                            correlation_reason="Span belonging to correlated trace",
                            reliability="HIGH",
                            metadata={"parent_span_id": sp.parent_span_id},
                        )
                    )

            # Runtime health
            health = self.telemetry_storage.get_runtime_health(sid)
            if health is not None:
                health_count += 1
                _add(
                    CorrelatedEvidenceItem(
                        incident_id=incident.incident_id,
                        evidence_type="HEALTH",
                        service_id=sid,
                        timestamp=health.evaluated_at,
                        source_record_id=f"health:{sid}:{health.evaluated_at.isoformat()}",
                        description=f"Runtime health {health.status}: {health.reason}",
                        observed_value=health.status,
                        severity="CRITICAL" if health.status == "UNAVAILABLE" else "WARNING" if health.status == "DEGRADED" else "INFO",
                        correlation_reason="Persisted runtime health evaluation",
                        reliability="HIGH",
                    )
                )

        # 3. Declared & observed dependencies
        correlator = RuntimeDependencyCorrelator(self.telemetry_storage, self.inventory_store)
        deps = correlator.correlate(limit=200)
        for d in deps:
            if d.source_service_id not in relevant and d.target_service_id not in relevant:
                continue
            ev_type = "OBSERVED_DEPENDENCY" if d.classification == "OBSERVED" else "DECLARED_DEPENDENCY"
            _add(
                CorrelatedEvidenceItem(
                    incident_id=incident.incident_id,
                    evidence_type=ev_type,  # type: ignore[arg-type]
                    service_id=d.source_service_id,
                    timestamp=d.last_observed_at or incident.detected_at,
                    source_record_id=f"dep:{d.source_service_id}->{d.target_service_id}:{d.classification}",
                    description=f"{d.source_service_id} -> {d.target_service_id} ({d.classification})",
                    severity="INFO",
                    correlation_reason=d.evidence_summary,
                    reliability="HIGH" if d.classification == "OBSERVED" else "MEDIUM",
                )
            )

        if metric_count == 0:
            missing_data.append("No metric samples found in investigation window.")
        if log_count == 0:
            missing_data.append("No structured logs found in investigation window.")
        if trace_count == 0:
            missing_data.append("No distributed traces found in investigation window.")
        if health_count == 0:
            missing_data.append("No persisted runtime health evaluations found.")

        items.sort(key=lambda x: (x.timestamp, x.evidence_id))

        counts: Dict[str, int] = {}
        for item in items:
            counts[item.evidence_type] = counts.get(item.evidence_type, 0) + 1

        return EvidenceCollection(
            incident_id=incident.incident_id,
            window=window,
            affected_services=incident.affected_services,
            relevant_services=relevant_services,
            items=items,
            counts_by_type=counts,
            missing_data_indicators=missing_data,
        )
