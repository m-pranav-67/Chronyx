"""Centralized application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    app_name: str = Field(default="Chronyx", description="Application name")
    product_identity: str = Field(default="AstraQ", description="Product identity")
    app_version: str = Field(default="0.1.0", description="Application version")
    environment: str = Field(default="development", description="Runtime environment")
    debug: bool = Field(default=False, description="Enable debug mode")
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 route prefix")

    host: str = Field(default="0.0.0.0", description="Server bind host")
    port: int = Field(default=8000, description="Server bind port")

    cors_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173",
        description="Comma-separated list of allowed CORS origins",
    )

    services_config_path: str | None = Field(
        default=None,
        description="Optional path to a YAML service discovery configuration file",
    )

    # Telemetry SQLite storage settings
    telemetry_db_path: str = Field(
        default="data/chronyx_telemetry.db",
        description="Path to the SQLite telemetry database file",
    )
    telemetry_sqlite_wal: bool = Field(
        default=True,
        description="Enable SQLite Write-Ahead Logging (WAL) mode",
    )
    telemetry_max_records: int = Field(
        default=100000,
        ge=100,
        description="Maximum retained records per telemetry table",
    )

    # Authentication & session settings
    auth_cookie_name: str = Field(
        default="chronyx_session",
        description="Name of the HttpOnly session cookie",
    )
    auth_session_ttl_minutes: int = Field(
        default=480,
        ge=5,
        description="Session lifetime in minutes",
    )
    auth_cookie_secure: bool = Field(
        default=False,
        description="Set Secure flag on session cookie (enable in HTTPS production)",
    )
    auth_cookie_samesite: str = Field(
        default="lax",
        description="SameSite policy for session cookie",
    )
    auth_login_max_attempts: int = Field(
        default=5,
        ge=1,
        description="Maximum failed login attempts before temporary throttling",
    )
    auth_login_window_seconds: int = Field(
        default=300,
        ge=10,
        description="Sliding window in seconds for login throttling",
    )
    telemetry_retention_hours: int = Field(
        default=24,
        ge=1,
        description="Retention duration in hours for telemetry records",
    )
    telemetry_query_limit: int = Field(
        default=500,
        ge=1,
        le=5000,
        description="Default maximum number of records returned per query",
    )
    telemetry_max_batch_size: int = Field(
        default=500,
        ge=1,
        le=5000,
        description="Maximum number of telemetry records accepted per batch request",
    )
    telemetry_max_attributes: int = Field(
        default=32,
        ge=1,
        le=256,
        description="Maximum number of attribute keys per telemetry record",
    )
    telemetry_max_message_length: int = Field(
        default=4096,
        ge=64,
        description="Maximum length of a structured log message",
    )
    telemetry_max_operation_length: int = Field(
        default=256,
        ge=16,
        description="Maximum length of a span operation_name",
    )

    # Runtime health evaluation thresholds (Phase 2, M3)
    health_evaluation_enabled: bool = Field(
        default=True,
        description="Enable runtime health evaluation",
    )
    health_telemetry_max_age_seconds: int = Field(
        default=300,
        ge=10,
        description="Maximum age in seconds for telemetry to be considered fresh",
    )
    health_evaluation_window_seconds: int = Field(
        default=300,
        ge=10,
        description="Time window in seconds for metric aggregation",
    )
    health_cpu_degraded_percent: float = Field(
        default=85.0,
        ge=1.0,
        le=100.0,
        description="CPU utilization percentage threshold for DEGRADED state",
    )
    health_memory_degraded_percent: float = Field(
        default=85.0,
        ge=1.0,
        le=100.0,
        description="Memory utilization percentage threshold for DEGRADED state",
    )
    health_latency_degraded_ms: float = Field(
        default=1000.0,
        ge=1.0,
        description="Request latency threshold in ms for DEGRADED state",
    )
    health_error_rate_degraded_percent: float = Field(
        default=5.0,
        ge=0.1,
        le=100.0,
        description="HTTP error rate percentage threshold for DEGRADED state",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
