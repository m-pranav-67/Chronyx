"""Service inventory normalization module."""

from typing import Any, Dict, List

from pydantic import ValidationError

from app.discovery.parser import ConfigurationParseError
from app.schemas.service import InventoryResult, Service, ServiceDependencyRef


def _normalize_dependencies(raw_deps: Any, service_id: str) -> List[ServiceDependencyRef]:
    """Normalize dependency entries (strings or mappings) into ServiceDependencyRef."""
    if raw_deps is None:
        return []
    if not isinstance(raw_deps, list):
        raise ConfigurationParseError(
            f"Service '{service_id}' dependencies must be a list."
        )

    normalized: List[ServiceDependencyRef] = []
    for item in raw_deps:
        if isinstance(item, str):
            normalized.append(ServiceDependencyRef(target=item, type="depends_on"))
        elif isinstance(item, dict):
            target = item.get("target") or item.get("id") or item.get("service")
            dep_type = item.get("type", "depends_on")
            if not target:
                raise ConfigurationParseError(
                    f"Service '{service_id}' has a dependency entry missing 'target'."
                )
            normalized.append(ServiceDependencyRef(target=str(target), type=str(dep_type)))
        else:
            raise ConfigurationParseError(
                f"Service '{service_id}' has an invalid dependency entry: {item!r}"
            )
    return normalized


def _normalize_ports(raw_ports: Any, service_id: str) -> List[int]:
    """Normalize port definitions into a list of integers."""
    if raw_ports is None:
        return []
    if isinstance(raw_ports, int):
        return [raw_ports]
    if not isinstance(raw_ports, list):
        raise ConfigurationParseError(
            f"Service '{service_id}' ports must be a list of integers."
        )
    ports: List[int] = []
    for port in raw_ports:
        try:
            ports.append(int(port))
        except (TypeError, ValueError) as exc:
            raise ConfigurationParseError(
                f"Service '{service_id}' has invalid port value: {port!r}"
            ) from exc
    return ports


def normalize_services(raw_services: List[Dict[str, Any]]) -> List[Service]:
    """Normalize raw parsed service dictionaries into validated Service models."""
    services: List[Service] = []
    seen_ids: set[str] = set()

    for idx, raw in enumerate(raw_services):
        raw_id = raw.get("id")
        if not raw_id or not str(raw_id).strip():
            raise ConfigurationParseError(
                f"Service at index {idx} is missing a valid 'id'."
            )
        service_id = str(raw_id).strip()
        if service_id in seen_ids:
            raise ConfigurationParseError(
                f"Duplicate service id '{service_id}' found in configuration."
            )
        seen_ids.add(service_id)

        name = str(raw.get("name") or service_id).strip()
        service_type = str(raw.get("type") or "service").strip()
        ports = _normalize_ports(raw.get("ports"), service_id)
        dependencies = _normalize_dependencies(raw.get("dependencies"), service_id)
        status = raw.get("status", "unknown")

        try:
            service = Service(
                id=service_id,
                name=name,
                type=service_type,
                ports=ports,
                dependencies=dependencies,
                status=status,
            )
        except ValidationError as exc:
            raise ConfigurationParseError(
                f"Validation failed for service '{service_id}': {exc}"
            ) from exc

        services.append(service)

    return services


def normalize_inventory(raw_services: List[Dict[str, Any]]) -> InventoryResult:
    """Normalize raw services and detect references to nonexistent services."""
    services = normalize_services(raw_services)
    known_ids = {service.id for service in services}
    unknown_dependencies: Dict[str, List[str]] = {}

    for service in services:
        for dep in service.dependencies:
            if dep.target not in known_ids:
                unknown_dependencies.setdefault(service.id, [])
                if dep.target not in unknown_dependencies[service.id]:
                    unknown_dependencies[service.id].append(dep.target)

    return InventoryResult(
        services=services,
        total_count=len(services),
        unknown_dependencies=unknown_dependencies,
    )
