"""Configurable evaluation rules and thresholds for runtime health."""

from dataclasses import dataclass

from app.core.config import Settings


@dataclass(frozen=True)
class HealthRules:
    """Deterministic thresholds and freshness rules."""

    enabled: bool
    max_age_seconds: int
    window_seconds: int
    cpu_degraded_percent: float
    memory_degraded_percent: float
    latency_degraded_ms: float
    error_rate_degraded_percent: float

    @classmethod
    def from_settings(cls, settings: Settings) -> "HealthRules":
        return cls(
            enabled=settings.health_evaluation_enabled,
            max_age_seconds=settings.health_telemetry_max_age_seconds,
            window_seconds=settings.health_evaluation_window_seconds,
            cpu_degraded_percent=settings.health_cpu_degraded_percent,
            memory_degraded_percent=settings.health_memory_degraded_percent,
            latency_degraded_ms=settings.health_latency_degraded_ms,
            error_rate_degraded_percent=settings.health_error_rate_degraded_percent,
        )
