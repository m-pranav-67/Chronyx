"""Tests for YAML configuration parsing and service inventory normalization."""

from pathlib import Path

import pytest

from app.discovery.inventory import normalize_inventory, normalize_services
from app.discovery.parser import ConfigurationParseError, parse_yaml_config, parse_yaml_file


def test_parse_yaml_file_valid_multiple_services(tmp_path: Path) -> None:
    config_file = tmp_path / "services.yaml"
    config_file.write_text(
        """
services:
  - id: api-gateway
    name: API Gateway
    type: gateway
    ports:
      - 8080
    dependencies:
      - user-service

  - id: user-service
    name: User Service
    type: backend
    ports:
      - 8001
    dependencies: []
""",
        encoding="utf-8",
    )

    raw = parse_yaml_file(config_file)
    result = normalize_inventory(raw)

    assert result.total_count == 2
    assert result.unknown_dependencies == {}
    assert result.services[0].id == "api-gateway"
    assert result.services[0].status == "unknown"
    assert result.services[0].dependencies[0].target == "user-service"
    assert result.services[1].id == "user-service"
    assert result.services[1].ports == [8001]


def test_parse_yaml_file_missing_file(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist.yaml"
    with pytest.raises(ConfigurationParseError, match="not found"):
        parse_yaml_file(missing)


def test_parse_yaml_config_rejects_empty_and_invalid_yaml() -> None:
    with pytest.raises(ConfigurationParseError, match="empty"):
        parse_yaml_config("   ")

    with pytest.raises(ConfigurationParseError, match="Invalid YAML syntax"):
        parse_yaml_config("services: [unclosed")


def test_parse_yaml_config_missing_required_fields() -> None:
    with pytest.raises(ConfigurationParseError, match="services"):
        parse_yaml_config("other_key: []")

    with pytest.raises(ConfigurationParseError, match="missing a valid 'id'"):
        normalize_services([{"name": "Unnamed Service"}])


def test_normalize_services_rejects_duplicate_ids_and_invalid_ports() -> None:
    with pytest.raises(ConfigurationParseError, match="Duplicate service id"):
        normalize_services([{"id": "svc-a"}, {"id": "svc-a"}])

    with pytest.raises(ConfigurationParseError, match="Validation failed"):
        normalize_services([{"id": "svc-a", "ports": [70000]}])

    with pytest.raises(ConfigurationParseError, match="invalid port value"):
        normalize_services([{"id": "svc-a", "ports": ["not-a-port"]}])


def test_normalize_inventory_detects_unknown_dependencies() -> None:
    raw = parse_yaml_config(
        """
services:
  - id: api-gateway
    name: API Gateway
    dependencies:
      - missing-service
"""
    )
    result = normalize_inventory(raw)
    assert result.total_count == 1
    assert result.unknown_dependencies == {"api-gateway": ["missing-service"]}


def test_normalize_inventory_empty_services() -> None:
    raw = parse_yaml_config("services: []")
    result = normalize_inventory(raw)
    assert result.total_count == 0
    assert result.services == []
    assert result.unknown_dependencies == {}
