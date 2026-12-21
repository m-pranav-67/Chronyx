# Chronyx — Service Discovery YAML Configuration

## Format

Chronyx accepts UTF-8 YAML configuration files describing services and their structural dependencies:

## Example Test Configuration

The following fixture (from `backend/tests/test_discovery.py`) is accepted by `POST /api/v1/discovery/parse`:

```yaml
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
```

## Validation Rules

- **Safe loading**: Parsed with `yaml.safe_load` to prevent arbitrary object deserialization.
- **Required fields**: Each service must have a non-empty, unique `id`. `name` defaults to `id` if omitted, `type` defaults to `"service"`, and `status` defaults to `"unknown"`.
- **Ports**: Must be integers in the range `1`–`65535`.
- **Dependencies**: May be strings (e.g. `user-service`, defaulting to type `depends_on`) or mappings with `target` and optional `type`.
- **Unknown dependencies**: `normalize_inventory()` records references to nonexistent service IDs in `unknown_dependencies` without fabricating nodes.

## Providing a Configuration File

1. **At startup**: Set `SERVICES_CONFIG_PATH=/path/to/services.yaml` in `backend/.env`.
2. **At runtime via API**:
   - Upload a file to `POST /api/v1/discovery/parse` (`multipart/form-data` with `file`), or
   - Send JSON `{ "yaml_content": "..." }` to `POST /api/v1/discovery/parse`.

Invalid YAML syntax or schema violations return `ConfigurationParseError` (mapped to HTTP `422 Unprocessable Entity` on the API).
