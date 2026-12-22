"""SQLite persistence for incidents and incident timelines."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.incidents.models import Incident, IncidentTimelineEvent


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class IncidentStorage:
    """Thread-safe SQLite storage for incidents sharing the WAL database."""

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
        """Create incidents and incident_timeline tables if they do not exist."""
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS incidents (
                    incident_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    status TEXT NOT NULL,
                    affected_services_json TEXT NOT NULL,
                    trigger_source TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    detected_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    resolved_at TEXT,
                    evidence_refs_json TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_incidents_status
                    ON incidents (status);
                CREATE INDEX IF NOT EXISTS idx_incidents_severity
                    ON incidents (severity);
                CREATE INDEX IF NOT EXISTS idx_incidents_detected_at
                    ON incidents (detected_at);

                CREATE TABLE IF NOT EXISTS incident_timeline (
                    event_id TEXT PRIMARY KEY,
                    incident_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    source_ref TEXT NOT NULL,
                    service_id TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_timeline_incident_ts
                    ON incident_timeline (incident_id, timestamp);
                """
            )

    def save_incident(self, incident: Incident) -> None:
        """Insert or update an incident record."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO incidents (
                    incident_id, title, description, severity, status,
                    affected_services_json, trigger_source, started_at, detected_at,
                    updated_at, resolved_at, evidence_refs_json, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    incident.incident_id,
                    incident.title,
                    incident.description,
                    incident.severity,
                    incident.status,
                    json.dumps(incident.affected_services),
                    incident.trigger_source,
                    _to_iso(incident.started_at),
                    _to_iso(incident.detected_at),
                    _to_iso(incident.updated_at),
                    _to_iso(incident.resolved_at),
                    json.dumps(incident.evidence_refs),
                    json.dumps(incident.metadata),
                ),
            )

    def get_incident(self, incident_id: str) -> Optional[Incident]:
        """Retrieve a single incident by ID."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM incidents WHERE incident_id = ?", (incident_id,)
            ).fetchone()
        if r is None:
            return None
        return self._row_to_incident(r)

    def list_incidents(
        self,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Tuple[List[Incident], bool]:
        """List incidents with optional status/severity filters and pagination."""
        clauses: List[str] = []
        params: List[object] = []
        if status:
            clauses.append("status = ?")
            params.append(status)
        if severity:
            clauses.append("severity = ?")
            params.append(severity)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM incidents {where_sql} ORDER BY detected_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > limit
        return [self._row_to_incident(r) for r in rows[:limit]], has_more

    def find_active_incident_for_service(self, service_id: str) -> Optional[Incident]:
        """Find an existing non-resolved incident affecting the given service."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM incidents
                WHERE status IN ('OPEN', 'INVESTIGATING', 'ROOT_CAUSE_IDENTIFIED')
                ORDER BY detected_at DESC
                LIMIT 100
                """
            ).fetchall()
        for r in rows:
            inc = self._row_to_incident(r)
            if service_id in inc.affected_services:
                return inc
        return None

    def add_timeline_event(self, event: IncidentTimelineEvent) -> None:
        """Persist a timeline event."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO incident_timeline (
                    event_id, incident_id, timestamp, event_type,
                    description, source_ref, service_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.incident_id,
                    _to_iso(event.timestamp),
                    event.event_type,
                    event.description,
                    event.source_ref,
                    event.service_id,
                ),
            )

    def get_timeline(self, incident_id: str, limit: int = 200) -> List[IncidentTimelineEvent]:
        """Retrieve timeline events for an incident ordered chronologically."""
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM incident_timeline
                WHERE incident_id = ?
                ORDER BY timestamp ASC
                LIMIT ?
                """,
                (incident_id, limit),
            ).fetchall()
        return [
            IncidentTimelineEvent(
                event_id=r["event_id"],
                incident_id=r["incident_id"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                event_type=r["event_type"],
                description=r["description"],
                source_ref=r["source_ref"],
                service_id=r["service_id"],
            )
            for r in rows
        ]

    @staticmethod
    def _row_to_incident(r: sqlite3.Row) -> Incident:
        return Incident(
            incident_id=r["incident_id"],
            title=r["title"],
            description=r["description"],
            severity=r["severity"],
            status=r["status"],
            affected_services=json.loads(r["affected_services_json"]),
            trigger_source=r["trigger_source"],
            started_at=_from_iso(r["started_at"]),  # type: ignore[arg-type]
            detected_at=_from_iso(r["detected_at"]),  # type: ignore[arg-type]
            updated_at=_from_iso(r["updated_at"]),  # type: ignore[arg-type]
            resolved_at=_from_iso(r["resolved_at"]),
            evidence_refs=json.loads(r["evidence_refs_json"]),
            metadata=json.loads(r["metadata_json"]),
        )


@lru_cache
def get_incident_storage() -> IncidentStorage:
    """FastAPI dependency provider for singleton IncidentStorage."""
    settings = get_settings()
    return IncidentStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )
