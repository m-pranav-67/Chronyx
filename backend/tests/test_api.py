"""Integration tests for Chronyx FastAPI endpoints."""

from fastapi.testclient import TestClient

from app.core.database import inventory_store
from app.main import app


client = TestClient(app)


def setup_function() -> None:
    inventory_store.clear()


def test_health_endpoint() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app"] == "Chronyx"
    assert data["product"] == "AstraQ"
    assert data["inventory"]["service_count"] == 0


def test_empty_inventory_and_graph_endpoints() -> None:
    empty_services = client.get("/api/v1/discovery/services")
    assert empty_services.status_code == 200
    assert empty_services.json() == []

    empty_graph = client.get("/api/v1/graph")
    assert empty_graph.status_code == 200
    empty_data = empty_graph.json()
    assert empty_data["nodes"] == []
    assert empty_data["edges"] == []
    assert empty_data["total_nodes"] == 0
    assert empty_data["total_edges"] == 0
    assert empty_data["cycles"] == []
    assert empty_data["missing_dependencies"] == {}

    missing_service = client.get("/api/v1/graph/web")
    assert missing_service.status_code == 404


def test_discovery_parse_json_and_graph_endpoints() -> None:
    yaml_payload = """
services:
  - id: web
    name: Web Frontend
    type: frontend
    ports: [3000]
    dependencies: [api]
  - id: api
    name: Core API
    type: api
    ports: [8000]
    dependencies: [db]
  - id: db
    name: Database
    type: database
    ports: [5432]
"""
    parse_resp = client.post("/api/v1/discovery/parse", json={"yaml_content": yaml_payload})
    assert parse_resp.status_code == 200
    parse_data = parse_resp.json()
    assert parse_data["discovered_count"] == 3
    assert parse_data["unknown_dependencies"] == {}

    services_resp = client.get("/api/v1/discovery/services")
    assert services_resp.status_code == 200
    assert len(services_resp.json()) == 3

    graph_resp = client.get("/api/v1/graph")
    assert graph_resp.status_code == 200
    graph_data = graph_resp.json()
    assert graph_data["total_nodes"] == 3
    assert graph_data["total_edges"] == 2
    assert {"source": "web", "target": "api", "type": "depends_on"} in graph_data["edges"]

    details_resp = client.get("/api/v1/graph/web")
    assert details_resp.status_code == 200
    details = details_resp.json()
    assert details["direct_dependencies"] == ["api"]
    assert details["transitive_dependencies"] == ["api", "db"]
    assert details["dependent_services"] == []

    missing_resp = client.get("/api/v1/graph/does-not-exist")
    assert missing_resp.status_code == 404


def test_discovery_parse_multipart_file_upload() -> None:
    yaml_bytes = b"services:\n  - id: worker\n    name: Worker\n    type: worker\n"
    resp = client.post(
        "/api/v1/discovery/parse",
        files={"file": ("services.yaml", yaml_bytes, "application/x-yaml")},
    )
    assert resp.status_code == 200
    assert resp.json()["discovered_count"] == 1


def test_discovery_parse_invalid_and_missing_payloads() -> None:
    missing_resp = client.post("/api/v1/discovery/parse")
    assert missing_resp.status_code == 400

    invalid_yaml_resp = client.post(
        "/api/v1/discovery/parse",
        json={"yaml_content": "services: [unclosed"},
    )
    assert invalid_yaml_resp.status_code == 422


def test_graph_missing_dependencies_and_cycles() -> None:
    yaml_payload = """
services:
  - id: svc-a
    name: Service A
    dependencies: [svc-b, ghost-svc]
  - id: svc-b
    name: Service B
    dependencies: [svc-a]
"""
    parse_resp = client.post("/api/v1/discovery/parse", json={"yaml_content": yaml_payload})
    assert parse_resp.status_code == 200
    assert parse_resp.json()["unknown_dependencies"] == {"svc-a": ["ghost-svc"]}

    graph_resp = client.get("/api/v1/graph")
    assert graph_resp.status_code == 200
    graph_data = graph_resp.json()
    assert graph_data["missing_dependencies"] == {"svc-a": ["ghost-svc"]}
    assert len(graph_data["cycles"]) == 1
    assert set(graph_data["cycles"][0]) == {"svc-a", "svc-b"}
