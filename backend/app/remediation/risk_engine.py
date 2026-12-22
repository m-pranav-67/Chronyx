"""Deterministic risk assessment engine and SQLite persistence."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.remediation.impact_analyzer import ImpactAnalyzer
from app.remediation.models import RemediationRecommendation
from app.remediation.risk_models import ImpactScope, RiskAssessment, RiskLevel


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class RiskStorage:
    """Thread-safe SQLite WAL storage for risk assessments."""

    def __init__(self, db_path: str | Path = "data/chronyx_telemetry.db", wal_mode: bool = True) -> None:
        self.db_path = Path(db_path)
        self.wal_mode = wal_mode
        self._lock = Lock()
        self.initialize()

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        if self.wal_mode:
            conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def initialize(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS remediation_risk_assessments (
                    assessment_id TEXT PRIMARY KEY,
                    recommendation_id TEXT UNIQUE NOT NULL,
                    incident_id TEXT NOT NULL,
                    investigation_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    risk_score REAL NOT NULL,
                    risk_level TEXT NOT NULL,
                    impact_scope_json TEXT NOT NULL,
                    affected_services_json TEXT NOT NULL,
                    potential_failure_modes_json TEXT NOT NULL,
                    preconditions_json TEXT NOT NULL,
                    mitigations_json TEXT NOT NULL,
                    reversibility TEXT NOT NULL,
                    confidence TEXT NOT NULL,
                    scoring_breakdown_json TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    assessed_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_risk_rec ON remediation_risk_assessments (recommendation_id);
                CREATE INDEX IF NOT EXISTS idx_risk_inc ON remediation_risk_assessments (incident_id);
                CREATE INDEX IF NOT EXISTS idx_risk_level ON remediation_risk_assessments (risk_level);
                CREATE INDEX IF NOT EXISTS idx_risk_ts ON remediation_risk_assessments (assessed_at);
                """
            )

    def save(self, assessment: RiskAssessment) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_risk_assessments (
                    assessment_id, recommendation_id, incident_id, investigation_id,
                    target_service_id, risk_score, risk_level, impact_scope_json,
                    affected_services_json, potential_failure_modes_json,
                    preconditions_json, mitigations_json, reversibility, confidence,
                    scoring_breakdown_json, explanation, assessed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    assessment.assessment_id,
                    assessment.recommendation_id,
                    assessment.incident_id,
                    assessment.investigation_id,
                    assessment.target_service_id,
                    assessment.risk_score,
                    assessment.risk_level,
                    assessment.impact_scope.model_dump_json(),
                    json.dumps(assessment.affected_services),
                    json.dumps(assessment.potential_failure_modes),
                    json.dumps(assessment.preconditions),
                    json.dumps(assessment.mitigations),
                    assessment.reversibility,
                    assessment.confidence,
                    json.dumps(assessment.scoring_breakdown),
                    assessment.explanation,
                    _to_iso(assessment.assessed_at),
                ),
            )

    def get_by_recommendation(self, recommendation_id: str) -> Optional[RiskAssessment]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_risk_assessments WHERE recommendation_id = ?",
                (recommendation_id,),
            ).fetchone()
        return self._row_to_model(r) if r else None

    def list_assessments(
        self,
        incident_id: Optional[str] = None,
        risk_level: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[RiskAssessment], bool]:
        clauses: List[str] = []
        params: List[object] = []
        if incident_id:
            clauses.append("incident_id = ?")
            params.append(incident_id)
        if risk_level:
            clauses.append("risk_level = ?")
            params.append(risk_level)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM remediation_risk_assessments {where_sql} ORDER BY assessed_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > limit
        return [self._row_to_model(r) for r in rows[:limit]], has_more

    @staticmethod
    def _row_to_model(r: sqlite3.Row) -> RiskAssessment:
        return RiskAssessment(
            assessment_id=r["assessment_id"],
            recommendation_id=r["recommendation_id"],
            incident_id=r["incident_id"],
            investigation_id=r["investigation_id"],
            target_service_id=r["target_service_id"],
            risk_score=r["risk_score"],
            risk_level=r["risk_level"],
            impact_scope=ImpactScope.model_validate_json(r["impact_scope_json"]),
            affected_services=json.loads(r["affected_services_json"]),
            potential_failure_modes=json.loads(r["potential_failure_modes_json"]),
            preconditions=json.loads(r["preconditions_json"]),
            mitigations=json.loads(r["mitigations_json"]),
            reversibility=r["reversibility"],
            confidence=r["confidence"],
            scoring_breakdown=json.loads(r["scoring_breakdown_json"]),
            explanation=r["explanation"],
            assessed_at=_from_iso(r["assessed_at"]),
        )


@lru_cache
def get_risk_storage() -> RiskStorage:
    settings = get_settings()
    return RiskStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )


class RiskEngine:
    """Deterministic risk and impact assessment engine."""

    _ACTION_BASE_RISK: Dict[str, float] = {
        "MANUAL_INVESTIGATION": 5.0,
        "DEPENDENCY_INVESTIGATION": 10.0,
        "SERVICE_SCALE": 25.0,
        "SERVICE_RESTART": 35.0,
        "RESOURCE_RECOVERY": 40.0,
        "CONFIGURATION_RESTORE": 50.0,
    }

    _REVERSIBILITY_RISK: Dict[str, float] = {
        "REVERSIBLE": 5.0,
        "PARTIALLY_REVERSIBLE": 15.0,
        "UNKNOWN": 20.0,
        "IRREVERSIBLE": 30.0,
    }

    _CONFIDENCE_PENALTY: Dict[str, float] = {
        "HIGH": 0.0,
        "MODERATE": 5.0,
        "LOW": 10.0,
        "INCONCLUSIVE": 15.0,
    }

    def __init__(self, storage: RiskStorage, impact_analyzer: ImpactAnalyzer) -> None:
        self.storage = storage
        self.impact_analyzer = impact_analyzer

    def assess(self, rec: RemediationRecommendation) -> RiskAssessment:
        existing = self.storage.get_by_recommendation(rec.recommendation_id)
        if existing is not None:
            return existing

        impact = self.impact_analyzer.analyze(rec.target_service_id)
        action_risk = self._ACTION_BASE_RISK.get(rec.action_category, 30.0)
        dep_risk = min(25.0, len(impact.transitive_dependents) * 8.0)
        rev_risk = self._REVERSIBILITY_RISK.get(rec.reversibility, 20.0)
        conf_risk = self._CONFIDENCE_PENALTY.get(rec.confidence, 10.0)

        breakdown = {
            "action_complexity_and_downtime": action_risk,
            "dependency_blast_radius": dep_risk,
            "reversibility_risk": rev_risk,
            "confidence_uncertainty": conf_risk,
        }
        score = max(0.0, min(100.0, round(sum(breakdown.values()), 2)))

        level: RiskLevel
        if score >= 75.0:
            level = "CRITICAL"
        elif score >= 50.0:
            level = "HIGH"
        elif score >= 25.0:
            level = "MODERATE"
        else:
            level = "LOW"

        affected = sorted({rec.target_service_id, *impact.transitive_dependents})
        mitigations = ["Obtain explicit operator approval before execution."]
        if rec.action_category in ("SERVICE_RESTART", "CONFIGURATION_RESTORE"):
            mitigations.append("Verify downstream dependent health and active traffic.")
        if rec.reversibility != "REVERSIBLE":
            mitigations.append("Confirm backup or rollback target before proceeding.")

        assessment = RiskAssessment(
            recommendation_id=rec.recommendation_id,
            incident_id=rec.incident_id,
            investigation_id=rec.investigation_id,
            target_service_id=rec.target_service_id,
            risk_score=score,
            risk_level=level,
            impact_scope=impact,
            affected_services=affected,
            potential_failure_modes=rec.potential_side_effects or ["Potential service disruption"],
            preconditions=rec.preconditions,
            mitigations=mitigations,
            reversibility=rec.reversibility,
            confidence=rec.confidence,
            scoring_breakdown=breakdown,
            explanation=(
                f"Action '{rec.action_category}' on '{rec.target_service_id}' scored {score}/100 "
                f"({level}) affecting {len(affected)} service(s)."
            ),
        )
        self.storage.save(assessment)
        return assessment
