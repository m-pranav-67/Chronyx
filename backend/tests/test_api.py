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


def test_discovery_and_graph_endpoints() -> None:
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
"""
    parse_resp = client.post("/api/v1/discovery/parse", json={"yaml_content": yaml_payload})
    assert parse_resp.status_code == 200
    assert parse_resp.json()["discovered_count"] == 2

    graph_resp = client.get("/api/v1/graph")
    assert graph_resp.status_code == 200
    graph_data = graph_resp.json()
    assert len(graph_data["nodes"]) == 2
    assert graph_data["edges"] == [
        {"source": "web", "target": "api", "type": "depends_on"}
    ]

    details_resp = client.get("/api/v1/graph/web")
    assert details_resp.status_code == 200
    assert details_resp.json()["direct_dependencies"] == ["api"]

    missing_resp = client.get("/api/v1/graph/does-not-exist")
    assert missing_resp.status_code == 404
