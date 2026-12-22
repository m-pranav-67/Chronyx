"""SQLite persistence for orchestrated RCA investigations."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.rca.candidates import RCAInvestigationResult
from app.rca.investigation_models import InvestigationRecord, StageExecutionRecord


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class InvestigationStorage:
    """Thread-safe SQLite storage for RCA investigations."""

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
        """Create rca_investigations table and indexes."""
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS rca_investigations (
                    investigation_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_stage TEXT,
                    stages_json TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT,
                    rca_result_json TEXT,
                    warnings_json TEXT NOT NULL,
                    error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_rca_inv_incident
                    ON rca_investigations (incident_id);
                CREATE INDEX IF NOT EXISTS idx_rca_inv_status
                    ON rca_investigations (status);
                CREATE INDEX IF NOT EXISTS idx_rca_inv_started_at
                    ON rca_investigations (started_at);
                """
            )

    def save_investigation(self, record: InvestigationRecord) -> None:
        """Persist or update an InvestigationRecord."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO rca_investigations (
                    investigation_id, incident_id, status, current_stage,
                    stages_json, started_at, completed_at, rca_result_json,
                    warnings_json, error
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.investigation_id,
                    record.incident_id,
                    record.status,
                    record.current_stage,
                    json.dumps([s.model_dump(mode="json") for s in record.stages]),
                    _to_iso(record.started_at),
                    _to_iso(record.completed_at),
                    record.rca_result.model_dump_json() if record.rca_result else None,
                    json.dumps(record.warnings),
                    record.error,
                ),
            )

    def get_investigation(self, investigation_id: str) -> Optional[InvestigationRecord]:
        """Retrieve an investigation by ID."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM rca_investigations WHERE investigation_id = ?",
                (investigation_id,),
            ).fetchone()
        if r is None:
            return None
        return self._row_to_record(r)

    def list_investigations(
        self,
        incident_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[InvestigationRecord], bool]:
        """List investigations with optional filters and pagination."""
        clauses: List[str] = []
        params: List[object] = []
        if incident_id:
            clauses.append("incident_id = ?")
            params.append(incident_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM rca_investigations {where_sql} ORDER BY started_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > limit
        return [self._row_to_record(r) for r in rows[:limit]], has_more

    @staticmethod
    def _row_to_record(r: sqlite3.Row) -> InvestigationRecord:
        return InvestigationRecord(
            investigation_id=r["investigation_id"],
            incident_id=r["incident_id"],
            status=r["status"],
            current_stage=r["current_stage"],
            stages=[StageExecutionRecord.model_validate(s) for s in json.loads(r["stages_json"])],
            started_at=_from_iso(r["started_at"]),  # type: ignore[arg-type]
            completed_at=_from_iso(r["completed_at"]),
            rca_result=(
                RCAInvestigationResult.model_validate_json(r["rca_result_json"])
                if r["rca_result_json"]
                else None
            ),
            warnings=json.loads(r["warnings_json"]),
            error=r["error"],
        )


@lru_cache
def get_investigation_storage() -> InvestigationStorage:
    """FastAPI dependency provider for singleton InvestigationStorage."""
    settings = get_settings()
    return InvestigationStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )
