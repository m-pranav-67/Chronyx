# Chronyx (AstraQ) — Frontend API Contract (v1)

Base URL: `http://localhost:8000/api/v1`

## CORS & React Frontend Integration

- Allowed origins are configured via `CORS_ORIGINS` in `backend/.env` (default: `http://localhost:3000,http://localhost:5173`).
- Configure your React app's API base URL (e.g. `VITE_API_BASE_URL=http://localhost:8000/api/v1` or `REACT_APP_API_BASE_URL=http://localhost:8000/api/v1`).
- All endpoints return JSON and use standard HTTP status codes (`200`, `400`, `404`, `422`, `500`).

## 1. Health Check

`GET /api/v1/health`

Returns live application metadata and current inventory count:

```json
{
  "status": "ok",
  "app": "Chronyx",
  "product": "AstraQ",
  "version": "0.1.0",
  "environment": "development",
  "timestamp": "2026-12-21T09:00:00+00:00",
  "inventory": {
    "service_count": 0
  }
}
```

## 2. Service Discovery

### List Discovered Services

`GET /api/v1/discovery/services`

Returns an array of normalized `Service` objects (`[]` when no configuration has been parsed).

### Parse Service Configuration

`POST /api/v1/discovery/parse`

Accepts either:
- `multipart/form-data` with a `file` field containing a UTF-8 `.yaml`/`.yml` file, or
- `application/json` with `{ "yaml_content": "<yaml string>" }`.

Returns:
- `200 OK` with `{ "discovered_count": <int>, "services": [...], "unknown_dependencies": { "<service_id>": ["<missing_target>"] } }`
- `400 Bad Request` (`{"detail": "..."}`) if neither file nor JSON payload is provided
- `422 Unprocessable Entity` (`{"detail": "..."}`) if the YAML syntax or service schema is invalid

## 3. Dependency Graph

### Get Full Dependency Graph

`GET /api/v1/graph`

Returns the frontend-compatible graph structure:

```json
{
  "nodes": [
    {
      "id": "service-id",
      "name": "Service Name",
      "type": "service",
      "status": "unknown"
    }
  ],
  "edges": [
    {
      "source": "source-service",
      "target": "target-service",
      "type": "depends_on"
    }
  ],
  "total_nodes": 1,
  "total_edges": 1,
  "cycles": [],
  "missing_dependencies": {},
  "metadata": {
    "node_count": 1,
    "edge_count": 1,
    "isolated_count": 0,
    "is_dag": true
  }
}
```

### Get Service Dependency Details

`GET /api/v1/graph/{service_id}`

Returns:
- `200 OK` with `service_id`, `name`, `status`, `direct_dependencies`, `transitive_dependencies`, `dependent_services`, `transitive_dependents`, `reachable_dependencies`, and `is_isolated`.
- `404 Not Found` (`{"detail": "..."}`) if no inventory is loaded or `service_id` does not exist.

## 4. Error Response Format

All error responses (`400`, `404`, `422`, `500`) return a consistent JSON object:

```json
{
  "detail": "Human-readable error message"
}
```
