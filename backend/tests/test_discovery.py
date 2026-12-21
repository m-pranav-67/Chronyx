"""Tests for YAML configuration parsing and service inventory normalization."""

import pytest

from app.discovery.inventory import normalize_services
from app.discovery.parser import ConfigurationParseError, parse_yaml_config


def test_parse_yaml_config_with_services_list() -> None:
    yaml_text = """
services:
  - id: auth-api
    name: Auth API
    type: api
    ports: [8080]
    dependencies:
      - target: user-db
        type: reads_from
  - id: user-db
    name: User Database
    type: database
    ports: [5432]
"""
    raw = parse_yaml_config(yaml_text)
    services = normalize_services(raw)
    assert len(services) == 2
    assert services[0].id == "auth-api"
    assert services[0].status == "unknown"
    assert services[0].dependencies[0].target == "user-db"
    assert services[0].dependencies[0].type == "reads_from"


def test_parse_yaml_config_rejects_empty_and_invalid_yaml() -> None:
    with pytest.raises(ConfigurationParseError):
        parse_yaml_config("   ")

    with pytest.raises(ConfigurationParseError):
        parse_yaml_config("services: [unclosed")


def test_normalize_services_rejects_duplicate_ids_and_invalid_ports() -> None:
    with pytest.raises(ConfigurationParseError, match="Duplicate service id"):
        normalize_services([{"id": "svc-a"}, {"id": "svc-a"}])

    with pytest.raises(ConfigurationParseError, match="Validation failed"):
        normalize_services([{"id": "svc-a", "ports": [70000]}])
