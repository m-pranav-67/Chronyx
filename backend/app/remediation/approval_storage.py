"""SQLite WAL persistence for approval requests and append-only audit events."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.remediation.approval_models import ApprovalAuditEvent, ApprovalRequest, ApprovalStatus


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class ApprovalStorage:
    """Thread-safe SQLite WAL storage for approvals and audit events."""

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
                CREATE TABLE IF NOT EXISTS remediation_approvals (
                    approval_id TEXT PRIMARY KEY,
                    recommendation_id TEXT NOT NULL,
                    incident_id TEXT NOT NULL,
                    investigation_id TEXT NOT NULL,
                    risk_assessment_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    action_category TEXT NOT NULL,
                    requested_by TEXT NOT NULL,
                    requested_at TEXT NOT NULL,
                    expires_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    recommendation_snapshot_json TEXT NOT NULL,
                    risk_assessment_snapshot_json TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    decision_by TEXT,
                    decision_at TEXT,
                    decision_reason TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_apr_rec ON remediation_approvals (recommendation_id);
                CREATE INDEX IF NOT EXISTS idx_apr_status ON remediation_approvals (status);
                CREATE INDEX IF NOT EXISTS idx_apr_expires ON remediation_approvals (expires_at);

                CREATE TABLE IF NOT EXISTS remediation_approval_audit (
                    event_id TEXT PRIMARY KEY,
                    approval_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_apr_audit_id ON remediation_approval_audit (approval_id);
                CREATE INDEX IF NOT EXISTS idx_apr_audit_ts ON remediation_approval_audit (timestamp);
                """
            )

    def save_approval(self, req: ApprovalRequest) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_approvals (
                    approval_id, recommendation_id, incident_id, investigation_id,
                    risk_assessment_id, target_service_id, action_category,
                    requested_by, requested_at, expires_at, status,
                    recommendation_snapshot_json, risk_assessment_snapshot_json,
                    payload_hash, decision_by, decision_at, decision_reason,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req.approval_id,
                    req.recommendation_id,
                    req.incident_id,
                    req.investigation_id,
                    req.risk_assessment_id,
                    req.target_service_id,
                    req.action_category,
                    req.requested_by,
                    _to_iso(req.requested_at),
                    _to_iso(req.expires_at),
                    req.status.value,
                    json.dumps(req.recommendation_snapshot),
                    json.dumps(req.risk_assessment_snapshot),
                    req.payload_hash,
                    req.decision_by,
                    _to_iso(req.decision_at),
                    req.decision_reason,
                    _to_iso(req.created_at),
                    _to_iso(req.updated_at),
                ),
            )

    def get_approval(self, approval_id: str) -> Optional[ApprovalRequest]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_approvals WHERE approval_id = ?",
                (approval_id,),
            ).fetchone()
        return self._row_to_model(r) if r else None

    def find_pending_by_recommendation(self, recommendation_id: str) -> Optional[ApprovalRequest]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_approvals WHERE recommendation_id = ? AND status = 'PENDING' LIMIT 1",
                (recommendation_id,),
            ).fetchone()
        return self._row_to_model(r) if r else None

    def find_latest_approved_for_recommendation(self, recommendation_id: str) -> Optional[ApprovalRequest]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                """
                SELECT * FROM remediation_approvals
                WHERE recommendation_id = ? AND status = 'APPROVED'
                ORDER BY decision_at DESC LIMIT 1
                """,
                (recommendation_id,),
            ).fetchone()
        return self._row_to_model(r) if r else None

    def list_approvals(
        self,
        recommendation_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[ApprovalRequest], bool]:
        clauses: List[str] = []
        params: List[object] = []
        if recommendation_id:
            clauses.append("recommendation_id = ?")
            params.append(recommendation_id)
        if status:
            clauses.append("status = ?")
            params.append(status)
        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([limit + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM remediation_approvals {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > limit
        return [self._row_to_model(r) for r in rows[:limit]], has_more

    def add_audit_event(self, event: ApprovalAuditEvent) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO remediation_approval_audit (
                    event_id, approval_id, event_type, actor, timestamp, reason, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.approval_id,
                    event.event_type,
                    event.actor,
                    _to_iso(event.timestamp),
                    event.reason,
                    json.dumps(event.metadata),
                ),
            )

    def get_audit_history(self, approval_id: str, limit: int = 200) -> List[ApprovalAuditEvent]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM remediation_approval_audit WHERE approval_id = ? ORDER BY timestamp ASC LIMIT ?",
                (approval_id, limit),
            ).fetchall()
        return [
            ApprovalAuditEvent(
                event_id=r["event_id"],
                approval_id=r["approval_id"],
                event_type=r["event_type"],
                actor=r["actor"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                reason=r["reason"],
                metadata=json.loads(r["metadata_json"]),
            )
            for r in rows
        ]

    @staticmethod
    def _row_to_model(r: sqlite3.Row) -> ApprovalRequest:
        return ApprovalRequest(
            approval_id=r["approval_id"],
            recommendation_id=r["recommendation_id"],
            incident_id=r["incident_id"],
            investigation_id=r["investigation_id"],
            risk_assessment_id=r["risk_assessment_id"],
            target_service_id=r["target_service_id"],
            action_category=r["action_category"],
            requested_by=r["requested_by"],
            requested_at=_from_iso(r["requested_at"]),  # type: ignore[arg-type]
            expires_at=_from_iso(r["expires_at"]),  # type: ignore[arg-type]
            status=ApprovalStatus(r["status"]),
            recommendation_snapshot=json.loads(r["recommendation_snapshot_json"]),
            risk_assessment_snapshot=json.loads(r["risk_assessment_snapshot_json"]),
            payload_hash=r["payload_hash"],
            decision_by=r["decision_by"],
            decision_at=_from_iso(r["decision_at"]),
            decision_reason=r["decision_reason"],
            created_at=_from_iso(r["created_at"]),  # type: ignore[arg-type]
            updated_at=_from_iso(r["updated_at"]),  # type: ignore[arg-type]
        )


@lru_cache
def get_approval_storage() -> ApprovalStorage:
    settings = get_settings()
    return ApprovalStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )
