"""SQLite WAL persistence for remediation executions, results, and audit events."""

from datetime import datetime, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import List, Optional, Tuple

from app.core.config import get_settings
from app.remediation.execution.models import (
    ExecutionAuditEvent,
    ExecutionMode,
    ExecutionRequest,
    ExecutionResult,
    ExecutionStatus,
    PreflightCheckResult,
)


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: str) -> datetime:
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class ExecutionStorage:
    """Thread-safe SQLite WAL storage for remediation executions."""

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
                CREATE TABLE IF NOT EXISTS remediation_executions (
                    execution_id TEXT PRIMARY KEY,
                    recommendation_id TEXT NOT NULL,
                    approval_id TEXT NOT NULL,
                    risk_assessment_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    action_category TEXT NOT NULL,
                    execution_mode TEXT NOT NULL,
                    requested_by TEXT NOT NULL,
                    requested_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    idempotency_key TEXT UNIQUE NOT NULL,
                    approved_payload_hash TEXT NOT NULL,
                    adapter_id TEXT NOT NULL,
                    preflight_result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_exec_rec ON remediation_executions (recommendation_id);
                CREATE INDEX IF NOT EXISTS idx_exec_apr ON remediation_executions (approval_id);
                CREATE INDEX IF NOT EXISTS idx_exec_status ON remediation_executions (status);
                CREATE INDEX IF NOT EXISTS idx_exec_svc ON remediation_executions (target_service_id);
                CREATE INDEX IF NOT EXISTS idx_exec_ts ON remediation_executions (created_at);

                CREATE TABLE IF NOT EXISTS remediation_execution_results (
                    execution_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    started_at TEXT NOT NULL,
                    completed_at TEXT NOT NULL,
                    adapter_id TEXT NOT NULL,
                    execution_mode TEXT NOT NULL,
                    output_summary TEXT NOT NULL,
                    structured_result_json TEXT NOT NULL,
                    error_code TEXT,
                    error_message TEXT,
                    side_effects_json TEXT NOT NULL,
                    verification_required INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS remediation_execution_audit (
                    event_id TEXT PRIMARY KEY,
                    execution_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    metadata_json TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_exec_audit_id ON remediation_execution_audit (execution_id);
                """
            )

    def save_execution(self, req: ExecutionRequest) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_executions (
                    execution_id, recommendation_id, approval_id, risk_assessment_id,
                    target_service_id, action_category, execution_mode, requested_by,
                    requested_at, status, idempotency_key, approved_payload_hash,
                    adapter_id, preflight_result_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req.execution_id,
                    req.recommendation_id,
                    req.approval_id,
                    req.risk_assessment_id,
                    req.target_service_id,
                    req.action_category,
                    req.execution_mode.value,
                    req.requested_by,
                    _to_iso(req.requested_at),
                    req.status.value,
                    req.idempotency_key,
                    req.approved_payload_hash,
                    req.adapter_id,
                    req.preflight_result.model_dump_json() if req.preflight_result else None,
                    _to_iso(req.created_at),
                    _to_iso(req.updated_at),
                ),
            )

    def get_execution(self, execution_id: str) -> Optional[ExecutionRequest]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_executions WHERE execution_id = ?",
                (execution_id,),
            ).fetchone()
        return self._row_to_exec(r) if r else None

    def get_by_idempotency_key(self, key: str) -> Optional[ExecutionRequest]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_executions WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
        return self._row_to_exec(r) if r else None

    def list_executions(
        self,
        recommendation_id: Optional[str] = None,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Tuple[List[ExecutionRequest], bool]:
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
                f"SELECT * FROM remediation_executions {where_sql} ORDER BY created_at DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > limit
        return [self._row_to_exec(r) for r in rows[:limit]], has_more

    def save_result(self, result: ExecutionResult) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO remediation_execution_results (
                    execution_id, status, started_at, completed_at, adapter_id,
                    execution_mode, output_summary, structured_result_json,
                    error_code, error_message, side_effects_json, verification_required
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    result.execution_id,
                    result.status.value,
                    _to_iso(result.started_at),
                    _to_iso(result.completed_at),
                    result.adapter_id,
                    result.execution_mode.value,
                    result.output_summary,
                    json.dumps(result.structured_result),
                    result.error_code,
                    result.error_message,
                    json.dumps(result.side_effects),
                    1 if result.verification_required else 0,
                ),
            )

    def get_result(self, execution_id: str) -> Optional[ExecutionResult]:
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM remediation_execution_results WHERE execution_id = ?",
                (execution_id,),
            ).fetchone()
        if r is None:
            return None
        return ExecutionResult(
            execution_id=r["execution_id"],
            status=ExecutionStatus(r["status"]),
            started_at=_from_iso(r["started_at"]),
            completed_at=_from_iso(r["completed_at"]),
            adapter_id=r["adapter_id"],
            execution_mode=ExecutionMode(r["execution_mode"]),
            output_summary=r["output_summary"],
            structured_result=json.loads(r["structured_result_json"]),
            error_code=r["error_code"],
            error_message=r["error_message"],
            side_effects=json.loads(r["side_effects_json"]),
            verification_required=bool(r["verification_required"]),
        )

    def add_audit_event(self, event: ExecutionAuditEvent) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO remediation_execution_audit (
                    event_id, execution_id, event_type, actor, timestamp, reason, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.execution_id,
                    event.event_type,
                    event.actor,
                    _to_iso(event.timestamp),
                    event.reason,
                    json.dumps(event.metadata),
                ),
            )

    def get_audit_history(self, execution_id: str, limit: int = 200) -> List[ExecutionAuditEvent]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM remediation_execution_audit WHERE execution_id = ? ORDER BY timestamp ASC LIMIT ?",
                (execution_id, limit),
            ).fetchall()
        return [
            ExecutionAuditEvent(
                event_id=r["event_id"],
                execution_id=r["execution_id"],
                event_type=r["event_type"],
                actor=r["actor"],
                timestamp=_from_iso(r["timestamp"]),
                reason=r["reason"],
                metadata=json.loads(r["metadata_json"]),
            )
            for r in rows
        ]

    @staticmethod
    def _row_to_exec(r: sqlite3.Row) -> ExecutionRequest:
        return ExecutionRequest(
            execution_id=r["execution_id"],
            recommendation_id=r["recommendation_id"],
            approval_id=r["approval_id"],
            risk_assessment_id=r["risk_assessment_id"],
            target_service_id=r["target_service_id"],
            action_category=r["action_category"],
            execution_mode=ExecutionMode(r["execution_mode"]),
            requested_by=r["requested_by"],
            requested_at=_from_iso(r["requested_at"]),
            status=ExecutionStatus(r["status"]),
            idempotency_key=r["idempotency_key"],
            approved_payload_hash=r["approved_payload_hash"],
            adapter_id=r["adapter_id"],
            preflight_result=(
                PreflightCheckResult.model_validate_json(r["preflight_result_json"])
                if r["preflight_result_json"]
                else None
            ),
            created_at=_from_iso(r["created_at"]),
            updated_at=_from_iso(r["updated_at"]),
        )


@lru_cache
def get_execution_storage() -> ExecutionStorage:
    settings = get_settings()
    return ExecutionStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
    )
