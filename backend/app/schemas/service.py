"""Pydantic models for service discovery and inventory representation."""

from typing import Dict, List, Literal

from pydantic import BaseModel, Field, field_validator


ServiceStatus = Literal["unknown", "healthy", "degraded", "unhealthy"]


class ServiceDependencyRef(BaseModel):
    """Represents a dependency reference declared by a service."""

    target: str = Field(..., min_length=1, description="Target service identifier")
    type: str = Field(default="depends_on", min_length=1, description="Dependency relationship type")

    @field_validator("target", "type")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Value must not be empty or whitespace")
        return cleaned


class Service(BaseModel):
    """Normalized service model stored in the Chronyx inventory."""

    id: str = Field(..., min_length=1, description="Unique service identifier")
    name: str = Field(..., min_length=1, description="Human-readable service name")
    type: str = Field(default="service", min_length=1, description="Service type (e.g., api, database, cache)")
    ports: List[int] = Field(default_factory=list, description="Exposed network ports")
    dependencies: List[ServiceDependencyRef] = Field(
        default_factory=list,
        description="List of services this service depends on",
    )
    status: ServiceStatus = Field(
        default="unknown",
        description="Current operational status; defaults to 'unknown' without live monitoring",
    )

    @field_validator("id", "name", "type")
    @classmethod
    def strip_required_strings(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be empty or whitespace")
        return cleaned

    @field_validator("ports")
    @classmethod
    def validate_ports(cls, ports: List[int]) -> List[int]:
        for port in ports:
            if port < 1 or port > 65535:
                raise ValueError(f"Port {port} is out of valid range (1-65535)")
        return ports


class InventoryResult(BaseModel):
    """Structured result of service inventory normalization."""

    services: List[Service] = Field(default_factory=list)
    total_count: int = Field(default=0, ge=0)
    unknown_dependencies: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Mapping of service IDs to referenced dependency targets not present in the inventory",
    )
