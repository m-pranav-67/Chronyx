"""SQLite WAL persistence for recovery verifications and rollback tracking."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.remediation.recovery.models import (
    RecoveryStatus,
    RecoveryVerification,
    RollbackAuditEvent,
    RollbackRecord,
    RollbackStatus,
)


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class RecoveryStorage:
    """Thread-safe SQLite WAL storage for recovery verifications and rollbacks."""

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
                CREATE TABLE IF NOT EXISTS remediation_recovery_verifications (
                    verification_id TEXT PRIMARY KEY,
                    execution_id TEXT UNIQUE NOT NULL,
                    recommendation_id TEXT NOT NULL,
                    incident_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    verification_status TEXT NOT NULL,
                    evidence_references_json TEXT NOT NULL,
                    health_before TEXT NOT NULL,
                    health_after TEXT NOT NULL,
                    verification_checks_json TEXT NOT NULL,
                    confidence TEXT NOT NULL,
                    explanation TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_ver_exec ON remediation_recovery_verifications (execution_id);
                CREATE INDEX IF NOT EXISTS idx_ver_rec ON remediation_recovery_verifications (recommendation_id);

                CREATE TABLE IF NOT EXISTS remediation_rollbacks (
                    rollback_id TEXT PRIMARY KEY,
                    execution_id TEXT NOT NULL,
                    recommendation_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    trigger TEXT NOT NULL,
                    rollback_status TEXT NOT NULL,
                    supporting_evidence_ids_json TEXT NOT NULL,
                    proposed_action TEXT NOT NULL,
                    approval_id TEXT,
                    rollback_execution_id TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_rbk_exec ON remediation_rollbacks (execution_id);
                CREATE INDEX IF NOT EXISTS idx_rbk_rec ON remediation_rollbacks (recommendation_id);

                CREATE TABLE IF NOT EXISTS remediation_rollback_audit (
                    event_id TEXT PRIMARY KEY,
                    rollback_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_rbk_audit_id ON remediation_rollback_audit (rollback_id);
                """
            )

    def save_verification(self, ver: RecoveryVerification) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_recovery_verifications (
                    verification_id, execution_id, recommendation_id, incident_id,
                    target_service_id, verification_status, evidence_references_json,
                    health_before, health_after, verification_checks_json,
                    confidence, explanation, started_at, completed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ver.verification_id,
                    ver.execution_id,
                    ver.recommendation_id,
                    ver.incident_id,
                    ver.target_service_id,
                    ver.verification_status.value,
                    json.dumps(ver.evidence_references),
                    ver.health_before,
                    ver.health_after,
                    json.dumps(ver.verification_checks),
                    ver.confidence,
                    ver.explanation,
                    _to_iso(ver.started_at),
                    _to_iso(ver.completed_at),
                ),
            )

    def get_verification(self, verification_id: str) -> Optional[RecoveryVerification]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_recovery_verifications WHERE verification_id = ?",
                (verification_id,),
            ).fetchone()
        return self._row_to_ver(r) if r else None

    def get_verification_by_execution(self, execution_id: str) -> Optional[RecoveryVerification]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_recovery_verifications WHERE execution_id = ?",
                (execution_id,),
            ).fetchone()
        return self._row_to_ver(r) if r else None

    def list_verifications(
        self,
        recommendation_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[RecoveryVerification], bool]:
        where_sql = "WHERE recommendation_id = ?" if recommendation_id else ""
        params: List[object] = [recommendation_id] if recommendation_id else []
        params.extend([limit + 1, offset])
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM remediation_recovery_verifications {where_sql} ORDER BY completed_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        has_more = len(rows) > limit
        return [self._row_to_ver(r) for r in rows[:limit]], has_more

    def save_rollback(self, rbk: RollbackRecord) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_rollbacks (
                    rollback_id, execution_id, recommendation_id, target_service_id,
                    reason, trigger, rollback_status, supporting_evidence_ids_json,
                    proposed_action, approval_id, rollback_execution_id, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rbk.rollback_id,
                    rbk.execution_id,
                    rbk.recommendation_id,
                    rbk.target_service_id,
                    rbk.reason,
                    rbk.trigger,
                    rbk.rollback_status.value,
                    json.dumps(rbk.supporting_evidence_ids),
                    rbk.proposed_action,
                    rbk.approval_id,
                    rbk.rollback_execution_id,
                    _to_iso(rbk.created_at),
                    _to_iso(rbk.updated_at),
                ),
            )

    def get_rollback(self, rollback_id: str) -> Optional[RollbackRecord]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_rollbacks WHERE rollback_id = ?",
                (rollback_id,),
            ).fetchone()
        return self._row_to_rbk(r) if r else None

    def list_rollbacks(
        self,
        recommendation_id: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[RollbackRecord], bool]:
        where_sql = "WHERE recommendation_id = ?" if recommendation_id else ""
        params: List[object] = [recommendation_id] if recommendation_id else []
        params.extend([limit + 1, offset])
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM remediation_rollbacks {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()
        has_more = len(rows) > limit
        return [self._row_to_rbk(r) for r in rows[:limit]], has_more

    def add_rollback_audit(self, event: RollbackAuditEvent) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO remediation_rollback_audit (
                    event_id, rollback_id, event_type, actor, timestamp, reason, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.rollback_id,
                    event.event_type,
                    event.actor,
                    _to_iso(event.timestamp),
                    event.reason,
                    json.dumps(event.metadata),
                ),
            )

    def get_rollback_audit(self, rollback_id: str, limit: int = 200) -> List[RollbackAuditEvent]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM remediation_rollback_audit WHERE rollback_id = ? ORDER BY timestamp ASC LIMIT ?",
                (rollback_id, limit),
            ).fetchall()
        return [
            RollbackAuditEvent(
                event_id=r["event_id"],
                rollback_id=r["rollback_id"],
                event_type=r["event_type"],
                actor=r["actor"],
                timestamp=_from_iso(r["timestamp"]),
                reason=r["reason"],
                metadata=json.loads(r["metadata_json"]),
            )
            for r in rows
        ]

    @staticmethod
    def _row_to_ver(r: sqlite3.Row) -> RecoveryVerification:
        return RecoveryVerification(
            verification_id=r["verification_id"],
            execution_id=r["execution_id"],
            recommendation_id=r["recommendation_id"],
            incident_id=r["incident_id"],
            target_service_id=r["target_service_id"],
            verification_status=RecoveryStatus(r["verification_status"]),
            evidence_references=json.loads(r["evidence_references_json"]),
            health_before=r["health_before"],
            health_after=r["health_after"],
            verification_checks=json.loads(r["verification_checks_json"]),
            confidence=r["confidence"],
            explanation=r["explanation"],
            started_at=_from_iso(r["started_at"]),
            completed_at=_from_iso(r["completed_at"]),
        )

    @staticmethod
    def _row_to_rbk(r: sqlite3.Row) -> RollbackRecord:
        return RollbackRecord(
            rollback_id=r["rollback_id"],
            execution_id=r["execution_id"],
            recommendation_id=r["recommendation_id"],
            target_service_id=r["target_service_id"],
            reason=r["reason"],
            trigger=r["trigger"],
            rollback_status=RollbackStatus(r["rollback_status"]),
            supporting_evidence_ids=json.loads(r["supporting_evidence_ids_json"]),
            proposed_action=r["proposed_action"],
            approval_id=r["approval_id"],
            rollback_execution_id=r["rollback_execution_id"],
            created_at=_from_iso(r["created_at"]),
            updated_at=_from_iso(r["updated_at"]),
        )


@lru_cache
def get_recovery_storage() -> RecoveryStorage:
    settings = get_settings()
    return RecoveryStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )
