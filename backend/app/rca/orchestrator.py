"""Sequential agentic RCA investigation orchestrator."""

from datetime import datetime, timezone
from typing import Callable, List, Tuple

from app.incidents.service import IncidentService
from app.rca.agents import (
    DependencyAnalysisAgent,
    IncidentTriageAgent,
    LogInvestigationAgent,
    RCASynthesisAgent,
    TelemetryAnalysisAgent,
    TraceInvestigationAgent,
)
from app.rca.engine import RCAEngine
from app.rca.evidence_correlator import EvidenceCorrelator
from app.rca.investigation_models import InvestigationRecord, StageExecutionRecord
from app.rca.investigation_storage import InvestigationStorage


class RCAOrchestrator:
    """Coordinates sequential RCA investigation stages with SQLite persistence."""

    def __init__(
        self,
        incident_service: IncidentService,
        evidence_correlator: EvidenceCorrelator,
        rca_engine: RCAEngine,
        investigation_storage: InvestigationStorage,
    ) -> None:
        self.incident_service = incident_service
        self.evidence_correlator = evidence_correlator
        self.investigation_storage = investigation_storage
        self.triage_agent = IncidentTriageAgent()
        self.telemetry_agent = TelemetryAnalysisAgent()
        self.trace_agent = TraceInvestigationAgent()
        self.log_agent = LogInvestigationAgent()
        self.dependency_agent = DependencyAnalysisAgent()
        self.synthesis_agent = RCASynthesisAgent(rca_engine)

    def run_investigation(self, incident_id: str) -> InvestigationRecord:
        """Execute the controlled sequential RCA workflow for an incident."""
        incident = self.incident_service.get_incident(incident_id)
        record = InvestigationRecord(
            incident_id=incident_id,
            status="RUNNING",
            started_at=datetime.now(timezone.utc),
        )
        self.investigation_storage.save_investigation(record)

        try:
            evidence = self.evidence_correlator.correlate(incident)
        except Exception as exc:
            record.status = "FAILED"
            record.error = f"Evidence correlation failed: {exc}"
            record.completed_at = datetime.now(timezone.utc)
            self.investigation_storage.save_investigation(record)
            return record

        stages: List[Tuple[str, Callable[[], dict]]] = [
            ("triage", lambda: self.triage_agent.run(incident, evidence)),
            ("telemetry_analysis", lambda: self.telemetry_agent.run(evidence)),
            ("trace_analysis", lambda: self.trace_agent.run(evidence)),
            ("log_analysis", lambda: self.log_agent.run(evidence)),
            ("dependency_analysis", lambda: self.dependency_agent.run(evidence)),
        ]

        any_stage_failed = False
        for stage_name, fn in stages:
            record.current_stage = stage_name
            st = StageExecutionRecord(
                stage_name=stage_name,
                status="RUNNING",
                started_at=datetime.now(timezone.utc),
            )
            try:
                out = fn()
                st.status = "COMPLETED"
                st.evidence_refs = list(out.get("evidence_refs", []))
                st.output_summary = out
            except Exception as exc:
                any_stage_failed = True
                st.status = "FAILED"
                st.error = str(exc)
                record.warnings.append(f"Stage '{stage_name}' failed: {exc}")
            finally:
                st.completed_at = datetime.now(timezone.utc)
                record.stages.append(st)
                self.investigation_storage.save_investigation(record)

        # Final synthesis stage
        record.current_stage = "rca_synthesis"
        synth_stage = StageExecutionRecord(
            stage_name="rca_synthesis",
            status="RUNNING",
            started_at=datetime.now(timezone.utc),
        )
        try:
            rca_result = self.synthesis_agent.run(incident, evidence)
            rca_result.investigation_id = record.investigation_id
            record.rca_result = rca_result
            record.warnings.extend(rca_result.investigation_warnings)
            synth_stage.status = "COMPLETED"
            synth_stage.evidence_refs = rca_result.supporting_evidence
            synth_stage.output_summary = {
                "overall_confidence": rca_result.overall_confidence,
                "candidate_count": len(rca_result.ranked_candidates),
            }
            record.status = "PARTIALLY_COMPLETED" if any_stage_failed else "COMPLETED"
        except Exception as exc:
            synth_stage.status = "FAILED"
            synth_stage.error = str(exc)
            record.status = "FAILED"
            record.error = f"RCA synthesis failed: {exc}"
        finally:
            synth_stage.completed_at = datetime.now(timezone.utc)
            record.stages.append(synth_stage)
            record.completed_at = datetime.now(timezone.utc)
            self.investigation_storage.save_investigation(record)

        return record
