"""Tests for Phase 4 Milestone 2 remediation risk and impact assessment."""

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.remediation import get_risk_engine
from app.core.database import inventory_store
from app.main import app
from app.remediation.impact_analyzer import ImpactAnalyzer
from app.remediation.models import RemediationRecommendation
from app.remediation.recommendation_storage import (
    RecommendationStorage,
    get_recommendation_storage,
)
from app.remediation.risk_engine import RiskEngine, RiskStorage, get_risk_storage
from app.schemas.service import Service, ServiceDependencyRef


@pytest.fixture()
def risk_client(tmp_path: Path):
    db_file = tmp_path / "risk.db"
    rec_storage = RecommendationStorage(db_path=db_file, wal_mode=True)
    risk_storage = RiskStorage(db_path=db_file, wal_mode=True)

    inventory_store.set_services(
        [
            Service(id="gateway", name="Gateway", dependencies=[ServiceDependencyRef(target="api")]),
            Service(id="api", name="API", dependencies=[ServiceDependencyRef(target="db")]),
            Service(id="db", name="Database"),
            Service(id="isolated", name="Isolated"),
        ]
    )
    engine = RiskEngine(storage=risk_storage, impact_analyzer=ImpactAnalyzer(inventory_store))

    app.dependency_overrides[get_recommendation_storage] = lambda: rec_storage
    app.dependency_overrides[get_risk_storage] = lambda: risk_storage
    app.dependency_overrides[get_risk_engine] = lambda: engine

    client = TestClient(app)
    yield client, rec_storage
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_risk_assessment_transitive_impact_and_deduplication(risk_client) -> None:
    client, rec_storage = risk_client

    rec_db = RemediationRecommendation(
        recommendation_id="rec-db",
        incident_id="inc-1",
        investigation_id="inv-1",
        target_service_id="db",
        action_category="SERVICE_RESTART",
        title="Restart db",
        description="Restart db",
        supporting_evidence_ids=["ev-1"],
        expected_outcome="DB recovers",
        reversibility="REVERSIBLE",
        confidence="HIGH",
    )
    rec_iso = RemediationRecommendation(
        recommendation_id="rec-iso",
        incident_id="inc-1",
        investigation_id="inv-1",
        target_service_id="isolated",
        action_category="MANUAL_INVESTIGATION",
        title="Investigate isolated",
        description="Investigate",
        supporting_evidence_ids=["ev-2"],
        expected_outcome="Root cause found",
        reversibility="REVERSIBLE",
        confidence="HIGH",
    )
    rec_storage.save_recommendation(rec_db)
    rec_storage.save_recommendation(rec_iso)

    r_db = client.post("/api/v1/remediation/recommendations/rec-db/assess-risk")
    assert r_db.status_code == 201
    db_data = r_db.json()
    assert set(db_data["affected_services"]) == {"api", "db", "gateway"}
    assert db_data["risk_level"] in ("MODERATE", "HIGH")

    r_iso = client.post("/api/v1/remediation/recommendations/rec-iso/assess-risk")
    assert r_iso.status_code == 201
    assert r_iso.json()["risk_level"] == "LOW"
    assert r_iso.json()["risk_score"] < db_data["risk_score"]

    # Duplicate assessment returns existing
    r_dup = client.post("/api/v1/remediation/recommendations/rec-db/assess-risk")
    assert r_dup.json()["assessment_id"] == db_data["assessment_id"]

    assert client.get("/api/v1/remediation/recommendations/rec-db/risk").status_code == 200
    assert client.get("/api/v1/remediation/risk-assessments").json()["returned_count"] == 2
