"""SQLite WAL persistence for remediation recommendations."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.remediation.models import RemediationRecommendation


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class RecommendationStorage:
    """Thread-safe SQLite storage for remediation recommendations."""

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
        """Create remediation_recommendations table and indexes."""
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS remediation_recommendations (
                    recommendation_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    investigation_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    action_category TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    supporting_evidence_ids_json TEXT NOT NULL,
                    expected_outcome TEXT NOT NULL,
                    preconditions_json TEXT NOT NULL,
                    potential_side_effects_json TEXT NOT NULL,
                    confidence TEXT NOT NULL,
                    reversibility TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_rec_incident
                    ON remediation_recommendations (incident_id);
                CREATE INDEX IF NOT EXISTS idx_rec_investigation
                    ON remediation_recommendations (investigation_id);
                CREATE INDEX IF NOT EXISTS idx_rec_service
                    ON remediation_recommendations (target_service_id);
                CREATE INDEX IF NOT EXISTS idx_rec_status
                    ON remediation_recommendations (status);
                """
            )

    def save_recommendation(self, rec: RemediationRecommendation) -> None:
        """Persist or update a RemediationRecommendation."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_recommendations (
                    recommendation_id, incident_id, investigation_id, target_service_id,
                    action_category, title, description, supporting_evidence_ids_json,
                    expected_outcome, preconditions_json, potential_side_effects_json,
                    confidence, reversibility, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rec.recommendation_id,
                    rec.incident_id,
                    rec.investigation_id,
                    rec.target_service_id,
                    rec.action_category,
                    rec.title,
                    rec.description,
                    json.dumps(rec.supporting_evidence_ids),
                    rec.expected_outcome,
                    json.dumps(rec.preconditions),
                    json.dumps(rec.potential_side_effects),
                    rec.confidence,
                    rec.reversibility,
                    rec.status,
                    _to_iso(rec.created_at),
                    _to_iso(rec.updated_at),
                ),
            )

    def get_recommendation(self, recommendation_id: str) -> Optional[RemediationRecommendation]:
        """Retrieve a recommendation by ID."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_recommendations WHERE recommendation_id = ?",
                (recommendation_id,),
            ).fetchone()
        return self._row_to_model(r) if r else None

    def find_existing(
        self, incident_id: str, target_service_id: str, action_category: str
    ) -> Optional[RemediationRecommendation]:
        """Prevent duplicate active recommendations for the same incident, service, and action."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                """
                SELECT * FROM remediation_recommendations
                WHERE incident_id = ? AND target_service_id = ? AND action_category = ? AND status = 'PROPOSED'
                LIMIT 1
                """,
                (incident_id, target_service_id, action_category),
            ).fetchone()
        return self._row_to_model(r) if r else None

    def list_recommendations(
        self,
        incident_id: Optional[str] = None,
        investigation_id: Optional[str] = None,
        target_service_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[RemediationRecommendation], bool]:
        """List recommendations with filtering and pagination."""
        clauses: List[str] = []
        params: List[object] = []
        if incident_id:
            clauses.append("incident_id = ?")
            params.append(incident_id)
        if investigation_id:
            clauses.append("investigation_id = ?")
            params.append(investigation_id)
        if target_service_id:
            clauses.append("target_service_id = ?")
            params.append(target_service_id)
        if status:
            clauses.append("status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM remediation_recommendations {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > limit
        return [self._row_to_model(r) for r in rows[:limit]], has_more

    @staticmethod
    def _row_to_model(r: sqlite3.Row) -> RemediationRecommendation:
        return RemediationRecommendation(
            recommendation_id=r["recommendation_id"],
            incident_id=r["incident_id"],
            investigation_id=r["investigation_id"],
            target_service_id=r["target_service_id"],
            action_category=r["action_category"],
            title=r["title"],
            description=r["description"],
            supporting_evidence_ids=json.loads(r["supporting_evidence_ids_json"]),
            expected_outcome=r["expected_outcome"],
            preconditions=json.loads(r["preconditions_json"]),
            potential_side_effects=json.loads(r["potential_side_effects_json"]),
            confidence=r["confidence"],
            reversibility=r["reversibility"],
            status=r["status"],
            created_at=_from_iso(r["created_at"]),
            updated_at=_from_iso(r["updated_at"]),
        )


@lru_cache
def get_recommendation_storage() -> RecommendationStorage:
    """FastAPI dependency provider for singleton RecommendationStorage."""
    settings = get_settings()
    return RecommendationStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )
