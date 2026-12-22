"""SQLite-backed telemetry storage with WAL mode and retention management."""

from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
from threading import Lock
from typing import Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.telemetry.evidence import HealthEvidenceItem, RuntimeDependencyRecord, RuntimeHealthEvaluation
from app.telemetry.models import (
    LogRecord,
    MetricSample,
    RuntimeServiceStatus,
    SpanRecord,
    TraceRecord,
)


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    return dt.astimezone(timezone.utc).isoformat()


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    return datetime.fromisoformat(value).astimezone(timezone.utc)


class TelemetryStorage:
    """Thread-safe, transaction-safe SQLite storage for Phase 2 telemetry."""

    def __init__(
        self,
        db_path: str | Path = "data/chronyx_telemetry.db",
        wal_mode: bool = True,
        retention_hours: int = 24,
        max_records: int = 100000,
        default_limit: int = 500,
    ) -> None:
        self.db_path = Path(db_path)
        self.wal_mode = wal_mode
        self.retention_hours = retention_hours
        self.max_records = max_records
        self.default_limit = default_limit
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
        """Create telemetry tables and indexes if they do not exist."""
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS metric_samples (
                    id TEXT PRIMARY KEY,
                    service_id TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    metric_value REAL NOT NULL,
                    unit TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    source TEXT NOT NULL,
                    resource_attributes TEXT NOT NULL,
                    metric_attributes TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_metrics_service_ts
                    ON metric_samples (service_id, timestamp);

                CREATE TABLE IF NOT EXISTS traces (
                    trace_id TEXT PRIMARY KEY,
                    root_service_id TEXT,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    duration_ms REAL NOT NULL,
                    status TEXT NOT NULL,
                    span_count INTEGER NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_traces_start_time
                    ON traces (start_time);

                CREATE TABLE IF NOT EXISTS spans (
                    trace_id TEXT NOT NULL,
                    span_id TEXT NOT NULL,
                    parent_span_id TEXT,
                    service_id TEXT NOT NULL,
                    operation_name TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT NOT NULL,
                    duration_ms REAL NOT NULL,
                    status TEXT NOT NULL,
                    span_kind TEXT NOT NULL,
                    attributes TEXT NOT NULL,
                    PRIMARY KEY (trace_id, span_id)
                );
                CREATE INDEX IF NOT EXISTS idx_spans_service_ts
                    ON spans (service_id, start_time);
                CREATE INDEX IF NOT EXISTS idx_spans_trace_id
                    ON spans (trace_id);

                CREATE TABLE IF NOT EXISTS logs (
                    id TEXT PRIMARY KEY,
                    service_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    trace_id TEXT,
                    span_id TEXT,
                    attributes TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_logs_service_ts
                    ON logs (service_id, timestamp);
                CREATE INDEX IF NOT EXISTS idx_logs_trace_id
                    ON logs (trace_id);

                CREATE TABLE IF NOT EXISTS runtime_service_observations (
                    service_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    last_observed_at TEXT,
                    last_telemetry_at TEXT,
                    observation_source TEXT,
                    evidence_summary TEXT
                );

                CREATE TABLE IF NOT EXISTS runtime_health_evaluations (
                    service_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    evaluated_at TEXT NOT NULL,
                    last_observed_at TEXT,
                    evidence_count INTEGER NOT NULL,
                    reason TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    staleness_seconds REAL,
                    evaluation_version TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS runtime_dependencies (
                    source_service_id TEXT NOT NULL,
                    target_service_id TEXT NOT NULL,
                    relationship_type TEXT NOT NULL,
                    evidence_type TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    first_observed_at TEXT,
                    last_observed_at TEXT,
                    observation_count INTEGER NOT NULL,
                    trace_ids_json TEXT NOT NULL,
                    span_ids_json TEXT NOT NULL,
                    evidence_summary TEXT NOT NULL,
                    PRIMARY KEY (source_service_id, target_service_id, classification)
                );
                CREATE INDEX IF NOT EXISTS idx_runtime_deps_source
                    ON runtime_dependencies (source_service_id);
                CREATE INDEX IF NOT EXISTS idx_runtime_deps_target
                    ON runtime_dependencies (target_service_id);
                """
            )

    def store_metric_samples(self, samples: List[MetricSample]) -> int:
        """Persist a batch of MetricSample records."""
        if not samples:
            return 0
        rows = [
            (
                s.id,
                s.service_id,
                s.metric_name,
                s.metric_value,
                s.unit,
                _to_iso(s.timestamp),
                s.source,
                json.dumps(s.resource_attributes),
                json.dumps(s.metric_attributes),
            )
            for s in samples
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO metric_samples (
                    id, service_id, metric_name, metric_value, unit,
                    timestamp, source, resource_attributes, metric_attributes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def store_traces(self, traces: List[TraceRecord]) -> int:
        """Persist a batch of TraceRecord summaries."""
        if not traces:
            return 0
        rows = [
            (
                t.trace_id,
                t.root_service_id,
                _to_iso(t.start_time),
                _to_iso(t.end_time),
                t.duration_ms,
                t.status,
                t.span_count,
            )
            for t in traces
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO traces (
                    trace_id, root_service_id, start_time, end_time,
                    duration_ms, status, span_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def store_spans(self, spans: List[SpanRecord]) -> int:
        """Persist a batch of SpanRecord entries."""
        if not spans:
            return 0
        rows = [
            (
                sp.trace_id,
                sp.span_id,
                sp.parent_span_id,
                sp.service_id,
                sp.operation_name,
                _to_iso(sp.start_time),
                _to_iso(sp.end_time),
                sp.duration_ms,
                sp.status,
                sp.span_kind,
                json.dumps(sp.attributes),
            )
            for sp in spans
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO spans (
                    trace_id, span_id, parent_span_id, service_id, operation_name,
                    start_time, end_time, duration_ms, status, span_kind, attributes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def store_logs(self, logs: List[LogRecord]) -> int:
        """Persist a batch of structured LogRecord entries."""
        if not logs:
            return 0
        rows = [
            (
                lg.id,
                lg.service_id,
                _to_iso(lg.timestamp),
                lg.severity,
                lg.message,
                lg.trace_id,
                lg.span_id,
                json.dumps(lg.attributes),
            )
            for lg in logs
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO logs (
                    id, service_id, timestamp, severity, message,
                    trace_id, span_id, attributes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
        return len(rows)

    def store_runtime_observation(self, obs: RuntimeServiceStatus) -> None:
        """Persist or update a runtime service observation."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runtime_service_observations (
                    service_id, status, last_observed_at, last_telemetry_at,
                    observation_source, evidence_summary
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    obs.service_id,
                    obs.status,
                    _to_iso(obs.last_observed_at),
                    _to_iso(obs.last_telemetry_at),
                    obs.observation_source,
                    obs.evidence_summary,
                ),
            )

    def get_metrics_by_service(
        self, service_id: str, limit: Optional[int] = None
    ) -> List[MetricSample]:
        """Retrieve bounded metric samples for a service ordered by timestamp desc."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM metric_samples
                WHERE service_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (service_id, lim),
            ).fetchall()
        return [
            MetricSample(
                id=r["id"],
                service_id=r["service_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                unit=r["unit"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                source=r["source"],
                resource_attributes=json.loads(r["resource_attributes"]),
                metric_attributes=json.loads(r["metric_attributes"]),
            )
            for r in rows
        ]

    def get_spans_by_trace(
        self, trace_id: str, limit: Optional[int] = None
    ) -> List[SpanRecord]:
        """Retrieve spans belonging to a trace ordered by start_time asc."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM spans
                WHERE trace_id = ?
                ORDER BY start_time ASC
                LIMIT ?
                """,
                (trace_id, lim),
            ).fetchall()
        return [
            SpanRecord(
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                parent_span_id=r["parent_span_id"],
                service_id=r["service_id"],
                operation_name=r["operation_name"],
                start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
                end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
                duration_ms=r["duration_ms"],
                status=r["status"],
                span_kind=r["span_kind"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows
        ]

    def get_logs_by_service(
        self, service_id: str, limit: Optional[int] = None
    ) -> List[LogRecord]:
        """Retrieve bounded logs for a service ordered by timestamp desc."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM logs
                WHERE service_id = ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (service_id, lim),
            ).fetchall()
        return [
            LogRecord(
                id=r["id"],
                service_id=r["service_id"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                severity=r["severity"],
                message=r["message"],
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows
        ]

    def get_logs_by_trace(
        self, trace_id: str, limit: Optional[int] = None
    ) -> List[LogRecord]:
        """Retrieve bounded logs correlated with a trace_id."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM logs
                WHERE trace_id = ?
                ORDER BY timestamp ASC
                LIMIT ?
                """,
                (trace_id, lim),
            ).fetchall()
        return [
            LogRecord(
                id=r["id"],
                service_id=r["service_id"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                severity=r["severity"],
                message=r["message"],
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows
        ]

    def get_recent_observations(
        self, limit: Optional[int] = None
    ) -> List[RuntimeServiceStatus]:
        """Retrieve recent runtime service observations."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM runtime_service_observations
                ORDER BY last_observed_at DESC
                LIMIT ?
                """,
                (lim,),
            ).fetchall()
        return [
            RuntimeServiceStatus(
                service_id=r["service_id"],
                status=r["status"],
                last_observed_at=_from_iso(r["last_observed_at"]),
                last_telemetry_at=_from_iso(r["last_telemetry_at"]),
                observation_source=r["observation_source"],
                evidence_summary=r["evidence_summary"],
            )
            for r in rows
        ]

    def query_metrics(
        self,
        service_id: Optional[str] = None,
        metric_name: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[MetricSample], bool]:
        """Query metric samples with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append("service_id = ?")
            params.append(service_id)
        if metric_name:
            clauses.append("metric_name = ?")
            params.append(metric_name)
        if start_time:
            clauses.append("timestamp >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("timestamp <= ?")
            params.append(_to_iso(end_time))

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_sql = "ASC" if sort_order.lower() == "asc" else "DESC"
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM metric_samples {where_sql} ORDER BY timestamp {order_sql} LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            MetricSample(
                id=r["id"],
                service_id=r["service_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                unit=r["unit"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                source=r["source"],
                resource_attributes=json.loads(r["resource_attributes"]),
                metric_attributes=json.loads(r["metric_attributes"]),
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def query_traces(
        self,
        service_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        status: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[TraceRecord], bool]:
        """Query trace summaries with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append(
                "trace_id IN (SELECT DISTINCT trace_id FROM spans WHERE service_id = ?)"
            )
            params.append(service_id)
        if trace_id:
            clauses.append("trace_id = ?")
            params.append(trace_id)
        if start_time:
            clauses.append("start_time >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("end_time <= ?")
            params.append(_to_iso(end_time))
        if status:
            clauses.append("status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM traces {where_sql} ORDER BY start_time DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            TraceRecord(
                trace_id=r["trace_id"],
                root_service_id=r["root_service_id"],
                start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
                end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
                duration_ms=r["duration_ms"],
                status=r["status"],
                span_count=r["span_count"],
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def get_trace_by_id(self, trace_id: str) -> Optional[TraceRecord]:
        """Retrieve a single TraceRecord by trace_id."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM traces WHERE trace_id = ?", (trace_id,)
            ).fetchone()
        if r is None:
            return None
        return TraceRecord(
            trace_id=r["trace_id"],
            root_service_id=r["root_service_id"],
            start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
            end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
            duration_ms=r["duration_ms"],
            status=r["status"],
            span_count=r["span_count"],
        )

    def query_logs(
        self,
        service_id: Optional[str] = None,
        severity: Optional[str] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search: Optional[str] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[LogRecord], bool]:
        """Query structured logs with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append("service_id = ?")
            params.append(service_id)
        if severity:
            clauses.append("severity = ?")
            params.append(severity)
        if trace_id:
            clauses.append("trace_id = ?")
            params.append(trace_id)
        if span_id:
            clauses.append("span_id = ?")
            params.append(span_id)
        if start_time:
            clauses.append("timestamp >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("timestamp <= ?")
            params.append(_to_iso(end_time))
        if search:
            clauses.append("message LIKE ?")
            params.append(f"%{search}%")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_sql = "ASC" if sort_order.lower() == "asc" else "DESC"
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM logs {where_sql} ORDER BY timestamp {order_sql} LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            LogRecord(
                id=r["id"],
                service_id=r["service_id"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                severity=r["severity"],
                message=r["message"],
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def delete_expired_records(
        self, now: Optional[datetime] = None
    ) -> Dict[str, int]:
        """Delete telemetry records older than retention_hours."""
        ref_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
        cutoff = _to_iso(ref_time - timedelta(hours=self.retention_hours))
        deleted: Dict[str, int] = {}
        with self._lock, self._connect() as conn:
            for table, col in [
                ("metric_samples", "timestamp"),
                ("spans", "start_time"),
                ("traces", "start_time"),
                ("logs", "timestamp"),
            ]:
                cur = conn.execute(f"DELETE FROM {table} WHERE {col} < ?", (cutoff,))
                deleted[table] = cur.rowcount
        return deleted

    def record_exists(self, table: str, key_col: str, key_val: str) -> bool:
        """Check whether a record with the given primary key already exists."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                f"SELECT 1 FROM {table} WHERE {key_col} = ? LIMIT 1", (key_val,)
            ).fetchone()
        return row is not None

    def get_metrics_in_window(
        self, service_id: str, start_time: datetime, end_time: datetime, limit: Optional[int] = None
    ) -> List[MetricSample]:
        """Retrieve bounded metric samples for a service within a UTC time window."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM metric_samples
                WHERE service_id = ? AND timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (service_id, _to_iso(start_time), _to_iso(end_time), lim),
            ).fetchall()
        return [
            MetricSample(
                id=r["id"],
                service_id=r["service_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                unit=r["unit"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                source=r["source"],
                resource_attributes=json.loads(r["resource_attributes"]),
                metric_attributes=json.loads(r["metric_attributes"]),
            )
            for r in rows
        ]

    def get_recent_spans(self, limit: Optional[int] = None) -> List[SpanRecord]:
        """Retrieve recent spans bounded by limit."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM spans
                ORDER BY start_time DESC
                LIMIT ?
                """,
                (lim,),
            ).fetchall()
        return [
            SpanRecord(
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                parent_span_id=r["parent_span_id"],
                service_id=r["service_id"],
                operation_name=r["operation_name"],
                start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
                end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
                duration_ms=r["duration_ms"],
                status=r["status"],
                span_kind=r["span_kind"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows
        ]

    def store_runtime_health(self, evaluation: RuntimeHealthEvaluation) -> None:
        """Persist or update a service's runtime health evaluation."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runtime_health_evaluations (
                    service_id, status, evaluated_at, last_observed_at,
                    evidence_count, reason, evidence_json, staleness_seconds, evaluation_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evaluation.service_id,
                    evaluation.status,
                    _to_iso(evaluation.evaluated_at),
                    _to_iso(evaluation.last_observed_at),
                    evaluation.evidence_count,
                    evaluation.reason,
                    json.dumps([e.model_dump(mode="json") for e in evaluation.evidence]),
                    evaluation.staleness_seconds,
                    evaluation.evaluation_version,
                ),
            )

    def get_runtime_health(self, service_id: str) -> Optional[RuntimeHealthEvaluation]:
        """Retrieve the latest persisted runtime health evaluation for a service."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM runtime_health_evaluations WHERE service_id = ?",
                (service_id,),
            ).fetchone()
        if row is None:
            return None
        return RuntimeHealthEvaluation(
            service_id=row["service_id"],
            status=row["status"],
            evaluated_at=_from_iso(row["evaluated_at"]),  # type: ignore[arg-type]
            last_observed_at=_from_iso(row["last_observed_at"]),
            evidence_count=row["evidence_count"],
            reason=row["reason"],
            evidence=[HealthEvidenceItem.model_validate(item) for item in json.loads(row["evidence_json"])],
            staleness_seconds=row["staleness_seconds"],
            evaluation_version=row["evaluation_version"],
        )

    def store_runtime_dependencies(self, deps: List[RuntimeDependencyRecord]) -> None:
        """Persist runtime dependency records."""
        if not deps:
            return
        rows = [
            (
                d.source_service_id,
                d.target_service_id,
                d.relationship_type,
                d.evidence_type,
                d.classification,
                _to_iso(d.first_observed_at),
                _to_iso(d.last_observed_at),
                d.observation_count,
                json.dumps(d.trace_ids),
                json.dumps(d.span_ids),
                d.evidence_summary,
            )
            for d in deps
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO runtime_dependencies (
                    source_service_id, target_service_id, relationship_type,
                    evidence_type, classification, first_observed_at, last_observed_at,
                    observation_count, trace_ids_json, span_ids_json, evidence_summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def get_runtime_dependencies(self, limit: Optional[int] = None) -> List[RuntimeDependencyRecord]:
        """Retrieve bounded persisted runtime dependency records."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM runtime_dependencies LIMIT ?",
                (lim,),
            ).fetchall()
        return [
            RuntimeDependencyRecord(
                source_service_id=r["source_service_id"],
                target_service_id=r["target_service_id"],
                relationship_type=r["relationship_type"],
                evidence_type=r["evidence_type"],
                classification=r["classification"],
                first_observed_at=_from_iso(r["first_observed_at"]),
                last_observed_at=_from_iso(r["last_observed_at"]),
                observation_count=r["observation_count"],
                trace_ids=json.loads(r["trace_ids_json"]),
                span_ids=json.loads(r["span_ids_json"]),
                evidence_summary=r["evidence_summary"],
            )
            for r in rows
        ]

    def query_metrics(
        self,
        service_id: Optional[str] = None,
        metric_name: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[MetricSample], bool]:
        """Query metric samples with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append("service_id = ?")
            params.append(service_id)
        if metric_name:
            clauses.append("metric_name = ?")
            params.append(metric_name)
        if start_time:
            clauses.append("timestamp >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("timestamp <= ?")
            params.append(_to_iso(end_time))

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_sql = "ASC" if sort_order.lower() == "asc" else "DESC"
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM metric_samples {where_sql} ORDER BY timestamp {order_sql} LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            MetricSample(
                id=r["id"],
                service_id=r["service_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                unit=r["unit"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                source=r["source"],
                resource_attributes=json.loads(r["resource_attributes"]),
                metric_attributes=json.loads(r["metric_attributes"]),
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def query_traces(
        self,
        service_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        status: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[TraceRecord], bool]:
        """Query trace summaries with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append(
                "trace_id IN (SELECT DISTINCT trace_id FROM spans WHERE service_id = ?)"
            )
            params.append(service_id)
        if trace_id:
            clauses.append("trace_id = ?")
            params.append(trace_id)
        if start_time:
            clauses.append("start_time >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("end_time <= ?")
            params.append(_to_iso(end_time))
        if status:
            clauses.append("status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM traces {where_sql} ORDER BY start_time DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            TraceRecord(
                trace_id=r["trace_id"],
                root_service_id=r["root_service_id"],
                start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
                end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
                duration_ms=r["duration_ms"],
                status=r["status"],
                span_count=r["span_count"],
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def get_trace_by_id(self, trace_id: str) -> Optional[TraceRecord]:
        """Retrieve a single TraceRecord by trace_id."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM traces WHERE trace_id = ?", (trace_id,)
            ).fetchone()
        if r is None:
            return None
        return TraceRecord(
            trace_id=r["trace_id"],
            root_service_id=r["root_service_id"],
            start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
            end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
            duration_ms=r["duration_ms"],
            status=r["status"],
            span_count=r["span_count"],
        )

    def query_logs(
        self,
        service_id: Optional[str] = None,
        severity: Optional[str] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search: Optional[str] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[LogRecord], bool]:
        """Query structured logs with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append("service_id = ?")
            params.append(service_id)
        if severity:
            clauses.append("severity = ?")
            params.append(severity)
        if trace_id:
            clauses.append("trace_id = ?")
            params.append(trace_id)
        if span_id:
            clauses.append("span_id = ?")
            params.append(span_id)
        if start_time:
            clauses.append("timestamp >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("timestamp <= ?")
            params.append(_to_iso(end_time))
        if search:
            clauses.append("message LIKE ?")
            params.append(f"%{search}%")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_sql = "ASC" if sort_order.lower() == "asc" else "DESC"
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM logs {where_sql} ORDER BY timestamp {order_sql} LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            LogRecord(
                id=r["id"],
                service_id=r["service_id"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                severity=r["severity"],
                message=r["message"],
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def span_exists(self, trace_id: str, span_id: str) -> bool:
        """Check whether a span with (trace_id, span_id) already exists."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM spans WHERE trace_id = ? AND span_id = ? LIMIT 1",
                (trace_id, span_id),
            ).fetchone()
        return row is not None

    def get_metrics_in_window(
        self, service_id: str, start_time: datetime, end_time: datetime, limit: Optional[int] = None
    ) -> List[MetricSample]:
        """Retrieve bounded metric samples for a service within a UTC time window."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM metric_samples
                WHERE service_id = ? AND timestamp >= ? AND timestamp <= ?
                ORDER BY timestamp DESC
                LIMIT ?
                """,
                (service_id, _to_iso(start_time), _to_iso(end_time), lim),
            ).fetchall()
        return [
            MetricSample(
                id=r["id"],
                service_id=r["service_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                unit=r["unit"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                source=r["source"],
                resource_attributes=json.loads(r["resource_attributes"]),
                metric_attributes=json.loads(r["metric_attributes"]),
            )
            for r in rows
        ]

    def get_recent_spans(self, limit: Optional[int] = None) -> List[SpanRecord]:
        """Retrieve recent spans bounded by limit."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM spans
                ORDER BY start_time DESC
                LIMIT ?
                """,
                (lim,),
            ).fetchall()
        return [
            SpanRecord(
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                parent_span_id=r["parent_span_id"],
                service_id=r["service_id"],
                operation_name=r["operation_name"],
                start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
                end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
                duration_ms=r["duration_ms"],
                status=r["status"],
                span_kind=r["span_kind"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows
        ]

    def store_runtime_health(self, evaluation: RuntimeHealthEvaluation) -> None:
        """Persist or update a service's runtime health evaluation."""
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO runtime_health_evaluations (
                    service_id, status, evaluated_at, last_observed_at,
                    evidence_count, reason, evidence_json, staleness_seconds, evaluation_version
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    evaluation.service_id,
                    evaluation.status,
                    _to_iso(evaluation.evaluated_at),
                    _to_iso(evaluation.last_observed_at),
                    evaluation.evidence_count,
                    evaluation.reason,
                    json.dumps([e.model_dump(mode="json") for e in evaluation.evidence]),
                    evaluation.staleness_seconds,
                    evaluation.evaluation_version,
                ),
            )

    def get_runtime_health(self, service_id: str) -> Optional[RuntimeHealthEvaluation]:
        """Retrieve the latest persisted runtime health evaluation for a service."""
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM runtime_health_evaluations WHERE service_id = ?",
                (service_id,),
            ).fetchone()
        if row is None:
            return None
        return RuntimeHealthEvaluation(
            service_id=row["service_id"],
            status=row["status"],
            evaluated_at=_from_iso(row["evaluated_at"]),  # type: ignore[arg-type]
            last_observed_at=_from_iso(row["last_observed_at"]),
            evidence_count=row["evidence_count"],
            reason=row["reason"],
            evidence=[HealthEvidenceItem.model_validate(item) for item in json.loads(row["evidence_json"])],
            staleness_seconds=row["staleness_seconds"],
            evaluation_version=row["evaluation_version"],
        )

    def store_runtime_dependencies(self, deps: List[RuntimeDependencyRecord]) -> None:
        """Persist runtime dependency records."""
        if not deps:
            return
        rows = [
            (
                d.source_service_id,
                d.target_service_id,
                d.relationship_type,
                d.evidence_type,
                d.classification,
                _to_iso(d.first_observed_at),
                _to_iso(d.last_observed_at),
                d.observation_count,
                json.dumps(d.trace_ids),
                json.dumps(d.span_ids),
                d.evidence_summary,
            )
            for d in deps
        ]
        with self._lock, self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO runtime_dependencies (
                    source_service_id, target_service_id, relationship_type,
                    evidence_type, classification, first_observed_at, last_observed_at,
                    observation_count, trace_ids_json, span_ids_json, evidence_summary
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )

    def get_runtime_dependencies(self, limit: Optional[int] = None) -> List[RuntimeDependencyRecord]:
        """Retrieve bounded persisted runtime dependency records."""
        lim = min(limit or self.default_limit, self.default_limit)
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM runtime_dependencies LIMIT ?",
                (lim,),
            ).fetchall()
        return [
            RuntimeDependencyRecord(
                source_service_id=r["source_service_id"],
                target_service_id=r["target_service_id"],
                relationship_type=r["relationship_type"],
                evidence_type=r["evidence_type"],
                classification=r["classification"],
                first_observed_at=_from_iso(r["first_observed_at"]),
                last_observed_at=_from_iso(r["last_observed_at"]),
                observation_count=r["observation_count"],
                trace_ids=json.loads(r["trace_ids_json"]),
                span_ids=json.loads(r["span_ids_json"]),
                evidence_summary=r["evidence_summary"],
            )
            for r in rows
        ]

    def query_metrics(
        self,
        service_id: Optional[str] = None,
        metric_name: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[MetricSample], bool]:
        """Query metric samples with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append("service_id = ?")
            params.append(service_id)
        if metric_name:
            clauses.append("metric_name = ?")
            params.append(metric_name)
        if start_time:
            clauses.append("timestamp >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("timestamp <= ?")
            params.append(_to_iso(end_time))

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_sql = "ASC" if sort_order.lower() == "asc" else "DESC"
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM metric_samples {where_sql} ORDER BY timestamp {order_sql} LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            MetricSample(
                id=r["id"],
                service_id=r["service_id"],
                metric_name=r["metric_name"],
                metric_value=r["metric_value"],
                unit=r["unit"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                source=r["source"],
                resource_attributes=json.loads(r["resource_attributes"]),
                metric_attributes=json.loads(r["metric_attributes"]),
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def query_traces(
        self,
        service_id: Optional[str] = None,
        trace_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        status: Optional[str] = None,
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[TraceRecord], bool]:
        """Query trace summaries with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append(
                "trace_id IN (SELECT DISTINCT trace_id FROM spans WHERE service_id = ?)"
            )
            params.append(service_id)
        if trace_id:
            clauses.append("trace_id = ?")
            params.append(trace_id)
        if start_time:
            clauses.append("start_time >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("end_time <= ?")
            params.append(_to_iso(end_time))
        if status:
            clauses.append("status = ?")
            params.append(status)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM traces {where_sql} ORDER BY start_time DESC LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            TraceRecord(
                trace_id=r["trace_id"],
                root_service_id=r["root_service_id"],
                start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
                end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
                duration_ms=r["duration_ms"],
                status=r["status"],
                span_count=r["span_count"],
            )
            for r in rows[:lim]
        ]
        return items, has_more

    def get_trace_by_id(self, trace_id: str) -> Optional[TraceRecord]:
        """Retrieve a single TraceRecord by trace_id."""
        with self._lock, self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM traces WHERE trace_id = ?", (trace_id,)
            ).fetchone()
        if r is None:
            return None
        return TraceRecord(
            trace_id=r["trace_id"],
            root_service_id=r["root_service_id"],
            start_time=_from_iso(r["start_time"]),  # type: ignore[arg-type]
            end_time=_from_iso(r["end_time"]),  # type: ignore[arg-type]
            duration_ms=r["duration_ms"],
            status=r["status"],
            span_count=r["span_count"],
        )

    def query_logs(
        self,
        service_id: Optional[str] = None,
        severity: Optional[str] = None,
        trace_id: Optional[str] = None,
        span_id: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        search: Optional[str] = None,
        sort_order: str = "desc",
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> Tuple[List[LogRecord], bool]:
        """Query structured logs with parameterized filters and pagination."""
        lim = min(limit or self.default_limit, self.default_limit)
        clauses: List[str] = []
        params: List[object] = []
        if service_id:
            clauses.append("service_id = ?")
            params.append(service_id)
        if severity:
            clauses.append("severity = ?")
            params.append(severity)
        if trace_id:
            clauses.append("trace_id = ?")
            params.append(trace_id)
        if span_id:
            clauses.append("span_id = ?")
            params.append(span_id)
        if start_time:
            clauses.append("timestamp >= ?")
            params.append(_to_iso(start_time))
        if end_time:
            clauses.append("timestamp <= ?")
            params.append(_to_iso(end_time))
        if search:
            clauses.append("message LIKE ?")
            params.append(f"%{search}%")

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order_sql = "ASC" if sort_order.lower() == "asc" else "DESC"
        params.extend([lim + 1, offset])

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                f"SELECT * FROM logs {where_sql} ORDER BY timestamp {order_sql} LIMIT ? OFFSET ?",
                params,
            ).fetchall()

        has_more = len(rows) > lim
        items = [
            LogRecord(
                id=r["id"],
                service_id=r["service_id"],
                timestamp=_from_iso(r["timestamp"]),  # type: ignore[arg-type]
                severity=r["severity"],
                message=r["message"],
                trace_id=r["trace_id"],
                span_id=r["span_id"],
                attributes=json.loads(r["attributes"]),
            )
            for r in rows[:lim]
        ]
        return items, has_more


@lru_cache
def get_telemetry_storage() -> TelemetryStorage:
    """FastAPI dependency provider for the singleton TelemetryStorage."""
    settings = get_settings()
    return TelemetryStorage(
        db_path=settings.telemetry_db_path,
        wal_mode=settings.telemetry_sqlite_wal,
        retention_hours=settings.telemetry_retention_hours,
        max_records=settings.telemetry_max_records,
        default_limit=settings.telemetry_query_limit,
    )
