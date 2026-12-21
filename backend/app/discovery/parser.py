"""YAML configuration parser for service discovery."""

from pathlib import Path
from typing import Any, Dict, List

import yaml


class ConfigurationParseError(ValueError):
    """Raised when a service configuration file or payload is invalid."""


def parse_yaml_config(raw_yaml: str) -> List[Dict[str, Any]]:
    """Parse a raw YAML string into a list of raw service configuration dicts.

    Supports either a top-level mapping with a `services` key (list or mapping)
    or a top-level list of service definitions.
    """
    if not raw_yaml or not raw_yaml.strip():
        raise ConfigurationParseError("Configuration content is empty.")

    try:
        data = yaml.safe_load(raw_yaml)
    except yaml.YAMLError as exc:
        raise ConfigurationParseError(f"Invalid YAML syntax: {exc}") from exc

    if data is None:
        raise ConfigurationParseError("Configuration YAML parsed to empty content.")

    if isinstance(data, dict):
        if "services" not in data:
            raise ConfigurationParseError(
                "Top-level mapping must contain a 'services' key."
            )
        services_raw = data["services"]
    elif isinstance(data, list):
        services_raw = data
    else:
        raise ConfigurationParseError(
            "Configuration root must be a mapping with 'services' or a list of services."
        )

    if isinstance(services_raw, dict):
        normalized_list: List[Dict[str, Any]] = []
        for service_id, details in services_raw.items():
            if not isinstance(details, dict):
                raise ConfigurationParseError(
                    f"Service '{service_id}' definition must be a mapping."
                )
            entry = dict(details)
            entry.setdefault("id", str(service_id))
            normalized_list.append(entry)
        return normalized_list

    if isinstance(services_raw, list):
        for idx, item in enumerate(services_raw):
            if not isinstance(item, dict):
                raise ConfigurationParseError(
                    f"Service entry at index {idx} must be a mapping."
                )
        return services_raw

    raise ConfigurationParseError("'services' must be a list or a mapping.")


def parse_yaml_file(file_path: str | Path) -> List[Dict[str, Any]]:
    """Read and parse a YAML service configuration file from disk."""
    path = Path(file_path)
    if not path.exists():
        raise ConfigurationParseError(f"Configuration file not found: {path}")
    if not path.is_file():
        raise ConfigurationParseError(f"Configuration path is not a file: {path}")

    return parse_yaml_config(path.read_text(encoding="utf-8"))
