"""Deterministic, evidence-driven runtime health evaluator."""

from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from app.core.database import InventoryStore
from app.telemetry.evidence import HealthEvidenceItem, RuntimeHealthEvaluation
from app.telemetry.models import MetricSample, RuntimeHealthState, RuntimeServiceStatus
from app.telemetry.rules import HealthRules
from app.telemetry.storage import TelemetryStorage


class RuntimeHealthEvaluator:
    """Evaluates service runtime health from persisted telemetry evidence."""

    def __init__(
        self,
        storage: TelemetryStorage,
        inventory_store: InventoryStore,
        rules: HealthRules,
    ) -> None:
        self.storage = storage
        self.inventory_store = inventory_store
        self.rules = rules

    def evaluate_service(
        self, service_id: str, now: Optional[datetime] = None
    ) -> RuntimeHealthEvaluation:
        """Evaluate runtime health for a single service."""
        eval_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)

        if not self.rules.enabled:
            return RuntimeHealthEvaluation(
                service_id=service_id,
                status="UNKNOWN",
                evaluated_at=eval_time,
                reason="Runtime health evaluation is disabled by configuration.",
            )

        if self.inventory_store.get_service(service_id) is None:
            return RuntimeHealthEvaluation(
                service_id=service_id,
                status="UNKNOWN",
                evaluated_at=eval_time,
                reason=f"Service '{service_id}' is not in the discovered inventory.",
            )

        window_start = eval_time - timedelta(seconds=self.rules.window_seconds)
        metrics = self.storage.get_metrics_in_window(service_id, window_start, eval_time)
        if not metrics:
            return RuntimeHealthEvaluation(
                service_id=service_id,
                status="UNKNOWN",
                evaluated_at=eval_time,
                reason="No telemetry metrics observed within the evaluation window.",
            )

        latest_ts = max(m.timestamp for m in metrics)
        staleness = (eval_time - latest_ts).total_seconds()
        if staleness > self.rules.max_age_seconds:
            return RuntimeHealthEvaluation(
                service_id=service_id,
                status="UNKNOWN",
                evaluated_at=eval_time,
                last_observed_at=latest_ts,
                staleness_seconds=staleness,
                reason=f"Telemetry is stale ({staleness:.1f}s > {self.rules.max_age_seconds}s max age).",
            )

        evidence: List[HealthEvidenceItem] = []
        unavailable_triggered = False
        degraded_triggered = False

        # Group latest/aggregated metrics by metric_name
        by_name: Dict[str, List[MetricSample]] = {}
        for m in metrics:
            by_name.setdefault(m.metric_name, []).append(m)

        # 1. Explicit availability check
        for avail_key in ("service.availability", "availability"):
            if avail_key in by_name:
                latest_avail = max(by_name[avail_key], key=lambda x: x.timestamp)
                is_down = latest_avail.metric_value <= 0.0
                if is_down:
                    unavailable_triggered = True
                evidence.append(
                    HealthEvidenceItem(
                        evidence_type="availability",
                        source=avail_key,
                        observed_value=latest_avail.metric_value,
                        threshold="> 0.0",
                        timestamp=latest_avail.timestamp,
                        rule="availability_check",
                        explanation="Service reported unavailable (0.0)." if is_down else "Service reported available.",
                        record_id=latest_avail.id,
                    )
                )

        # 2. CPU utilization
        if "cpu.utilization" in by_name:
            cpu_samples = by_name["cpu.utilization"]
            avg_cpu = sum(s.metric_value for s in cpu_samples) / len(cpu_samples)
            latest_cpu = max(cpu_samples, key=lambda x: x.timestamp)
            exceeded = avg_cpu > self.rules.cpu_degraded_percent
            if exceeded:
                degraded_triggered = True
            evidence.append(
                HealthEvidenceItem(
                    evidence_type="metric",
                    source="cpu.utilization",
                    observed_value=round(avg_cpu, 2),
                    threshold=self.rules.cpu_degraded_percent,
                    timestamp=latest_cpu.timestamp,
                    rule="cpu_degraded_threshold",
                    explanation=(
                        f"Average CPU {avg_cpu:.1f}% exceeds {self.rules.cpu_degraded_percent}%."
                        if exceeded
                        else f"Average CPU {avg_cpu:.1f}% is within threshold."
                    ),
                    record_id=latest_cpu.id,
                )
            )

        # 3. Memory utilization
        if "memory.utilization" in by_name:
            mem_samples = by_name["memory.utilization"]
            avg_mem = sum(s.metric_value for s in mem_samples) / len(mem_samples)
            latest_mem = max(mem_samples, key=lambda x: x.timestamp)
            exceeded = avg_mem > self.rules.memory_degraded_percent
            if exceeded:
                degraded_triggered = True
            evidence.append(
                HealthEvidenceItem(
                    evidence_type="metric",
                    source="memory.utilization",
                    observed_value=round(avg_mem, 2),
                    threshold=self.rules.memory_degraded_percent,
                    timestamp=latest_mem.timestamp,
                    rule="memory_degraded_threshold",
                    explanation=(
                        f"Average memory {avg_mem:.1f}% exceeds {self.rules.memory_degraded_percent}%."
                        if exceeded
                        else f"Average memory {avg_mem:.1f}% is within threshold."
                    ),
                    record_id=latest_mem.id,
                )
            )

        # 4. Request latency
        if "http.request.latency" in by_name:
            lat_samples = by_name["http.request.latency"]
            avg_lat = sum(s.metric_value for s in lat_samples) / len(lat_samples)
            latest_lat = max(lat_samples, key=lambda x: x.timestamp)
            exceeded = avg_lat > self.rules.latency_degraded_ms
            if exceeded:
                degraded_triggered = True
            evidence.append(
                HealthEvidenceItem(
                    evidence_type="metric",
                    source="http.request.latency",
                    observed_value=round(avg_lat, 2),
                    threshold=self.rules.latency_degraded_ms,
                    timestamp=latest_lat.timestamp,
                    rule="latency_degraded_threshold",
                    explanation=(
                        f"Average latency {avg_lat:.1f}ms exceeds {self.rules.latency_degraded_ms}ms."
                        if exceeded
                        else f"Average latency {avg_lat:.1f}ms is within threshold."
                    ),
                    record_id=latest_lat.id,
                )
            )

        # 5. Error rate (requires valid request_count denominator)
        if "http.error.count" in by_name and "http.request.count" in by_name:
            err_sum = sum(s.metric_value for s in by_name["http.error.count"])
            req_sum = sum(s.metric_value for s in by_name["http.request.count"])
            if req_sum > 0:
                err_rate = (err_sum / req_sum) * 100.0
                latest_err = max(by_name["http.error.count"], key=lambda x: x.timestamp)
                exceeded = err_rate > self.rules.error_rate_degraded_percent
                if exceeded:
                    degraded_triggered = True
                evidence.append(
                    HealthEvidenceItem(
                        evidence_type="metric",
                        source="http.error.rate",
                        observed_value=round(err_rate, 2),
                        threshold=self.rules.error_rate_degraded_percent,
                        timestamp=latest_err.timestamp,
                        rule="error_rate_degraded_threshold",
                        explanation=(
                            f"Error rate {err_rate:.1f}% exceeds {self.rules.error_rate_degraded_percent}%."
                            if exceeded
                            else f"Error rate {err_rate:.1f}% is within threshold."
                        ),
                        record_id=latest_err.id,
                    )
                )

        # Precedence: UNAVAILABLE > DEGRADED > HEALTHY
        final_status: RuntimeHealthState
        if unavailable_triggered:
            final_status = "UNAVAILABLE"
            reason = "Explicit unavailability evidence observed."
        elif degraded_triggered:
            final_status = "DEGRADED"
            reason = "One or more fresh telemetry metrics exceeded degraded thresholds."
        else:
            final_status = "HEALTHY"
            reason = "Fresh telemetry observed with all evaluated signals within thresholds."

        evaluation = RuntimeHealthEvaluation(
            service_id=service_id,
            status=final_status,
            evaluated_at=eval_time,
            last_observed_at=latest_ts,
            evidence_count=len(evidence),
            reason=reason,
            evidence=evidence,
            staleness_seconds=round(staleness, 2),
        )

        # Persist summary observation & full evaluation
        self.storage.store_runtime_observation(
            RuntimeServiceStatus(
                service_id=service_id,
                status=final_status,
                last_observed_at=eval_time,
                last_telemetry_at=latest_ts,
                observation_source="health_evaluator",
                evidence_summary=reason,
            )
        )
        self.storage.store_runtime_health(evaluation)
        return evaluation

    def evaluate_all(self, now: Optional[datetime] = None) -> List[RuntimeHealthEvaluation]:
        """Evaluate runtime health for all services in the discovered inventory."""
        services = self.inventory_store.get_services()
        return [self.evaluate_service(svc.id, now=now) for svc in services]
