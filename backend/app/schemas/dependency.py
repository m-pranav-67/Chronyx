"""Pydantic models for dependency edges and graph API responses."""

from typing import Dict, List

from pydantic import BaseModel, Field, field_validator


class DependencyEdge(BaseModel):
    """Directed structural dependency edge between two services."""

    source: str = Field(..., min_length=1, description="Source service identifier")
    target: str = Field(..., min_length=1, description="Target service identifier")
    type: str = Field(default="depends_on", min_length=1, description="Dependency relationship type")

    @field_validator("source", "target", "type")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be empty or whitespace")
        return cleaned


class GraphNodeResponse(BaseModel):
    """Frontend-compatible graph node representation."""

    id: str
    name: str
    status: str = "unknown"


class GraphResponse(BaseModel):
    """Frontend-compatible dependency graph response."""

    nodes: List[GraphNodeResponse] = Field(default_factory=list)
    edges: List[DependencyEdge] = Field(default_factory=list)
    cycles: List[List[str]] = Field(default_factory=list)
    missing_dependencies: Dict[str, List[str]] = Field(default_factory=dict)


class ServiceGraphDetailsResponse(BaseModel):
    """Detailed structural dependency view for a single service."""

    service_id: str
    name: str
    status: str
    direct_dependencies: List[str] = Field(default_factory=list)
    transitive_dependencies: List[str] = Field(default_factory=list)
    dependent_services: List[str] = Field(default_factory=list)
    transitive_dependents: List[str] = Field(default_factory=list)
    reachable_dependencies: List[str] = Field(default_factory=list)
    is_isolated: bool = False
