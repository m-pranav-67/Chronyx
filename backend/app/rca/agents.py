"""Deterministic investigation agents for Chronyx Phase 3, M4."""

from typing import Any, Dict, List

from app.incidents.models import Incident
from app.rca.candidates import RCAInvestigationResult
from app.rca.engine import RCAEngine
from app.rca.models import EvidenceCollection


class IncidentTriageAgent:
    """Validates incident scope, severity, and affected services."""

    name = "triage"

    def run(self, incident: Incident, evidence: EvidenceCollection) -> Dict[str, Any]:
        return {
            "incident_id": incident.incident_id,
            "severity": incident.severity,
            "affected_services": incident.affected_services,
            "relevant_services": evidence.relevant_services,
            "evidence_refs": [
                i.evidence_id for i in evidence.items if i.evidence_type == "INCIDENT_EVENT"
            ],
        }


class TelemetryAnalysisAgent:
    """Summarizes metric anomalies within the investigation window."""

    name = "telemetry_analysis"

    def run(self, evidence: EvidenceCollection) -> Dict[str, Any]:
        metrics = [i for i in evidence.items if i.evidence_type == "METRIC"]
        return {
            "metric_count": len(metrics),
            "services_with_metrics": sorted({m.service_id for m in metrics}),
            "evidence_refs": [m.evidence_id for m in metrics],
        }


class TraceInvestigationAgent:
    """Summarizes distributed traces and error spans."""

    name = "trace_analysis"

    def run(self, evidence: EvidenceCollection) -> Dict[str, Any]:
        traces = [i for i in evidence.items if i.evidence_type == "TRACE"]
        spans = [i for i in evidence.items if i.evidence_type == "SPAN"]
        error_spans = [s for s in spans if s.severity == "ERROR"]
        return {
            "trace_count": len(traces),
            "span_count": len(spans),
            "error_span_count": len(error_spans),
            "evidence_refs": [t.evidence_id for t in traces] + [s.evidence_id for s in error_spans],
        }


class LogInvestigationAgent:
    """Extracts relevant error and warning log evidence."""

    name = "log_analysis"

    def run(self, evidence: EvidenceCollection) -> Dict[str, Any]:
        logs = [i for i in evidence.items if i.evidence_type == "LOG"]
        errors = [lg for lg in logs if lg.severity in ("ERROR", "CRITICAL", "WARNING")]
        return {
            "log_count": len(logs),
            "error_or_warning_count": len(errors),
            "evidence_refs": [lg.evidence_id for lg in errors],
        }


class DependencyAnalysisAgent:
    """Summarizes declared and observed dependency relationships."""

    name = "dependency_analysis"

    def run(self, evidence: EvidenceCollection) -> Dict[str, Any]:
        obs = [i for i in evidence.items if i.evidence_type == "OBSERVED_DEPENDENCY"]
        decl = [i for i in evidence.items if i.evidence_type == "DECLARED_DEPENDENCY"]
        return {
            "observed_count": len(obs),
            "declared_only_count": len(decl),
            "evidence_refs": [d.evidence_id for d in obs + decl],
        }


class RCASynthesisAgent:
    """Invokes the deterministic RCAEngine to rank root-cause candidates."""

    name = "rca_synthesis"

    def __init__(self, engine: RCAEngine) -> None:
        self.engine = engine

    def run(
        self, incident: Incident, evidence: EvidenceCollection
    ) -> RCAInvestigationResult:
        return self.engine.analyze(incident, evidence)
