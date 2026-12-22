"""Tests for Phase 4 Milestone 1 remediation recommendation engine and API."""

from datetime import datetime, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.remediation import get_recommendation_engine
from app.core.database import inventory_store
from app.incidents.models import Incident
from app.incidents.storage import IncidentStorage, get_incident_storage
from app.main import app
from app.rca.candidates import RCACandidate, RCAInvestigationResult
from app.rca.investigation_models import InvestigationRecord
from app.rca.investigation_storage import InvestigationStorage, get_investigation_storage
from app.rca.models import InvestigationWindow
from app.remediation.recommendation_engine import RecommendationEngine
from app.remediation.recommendation_storage import (
    RecommendationStorage,
    get_recommendation_storage,
)


@pytest.fixture()
def rec_client(tmp_path: Path):
    db_file = tmp_path / "rec.db"
    inc_storage = IncidentStorage(db_path=db_file, wal_mode=True)
    inv_storage = InvestigationStorage(db_path=db_file, wal_mode=True)
    rec_storage = RecommendationStorage(db_path=db_file, wal_mode=True)
    engine = RecommendationEngine(storage=rec_storage)

    app.dependency_overrides[get_incident_storage] = lambda: inc_storage
    app.dependency_overrides[get_investigation_storage] = lambda: inv_storage
    app.dependency_overrides[get_recommendation_storage] = lambda: rec_storage
    app.dependency_overrides[get_recommendation_engine] = lambda: engine

    client = TestClient(app)
    yield client, inc_storage, inv_storage, rec_storage
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_generate_deduplicate_and_list_recommendations(rec_client) -> None:
    client, inc_storage, inv_storage, _ = rec_client
    now = datetime.now(timezone.utc)

    inc = Incident(
        incident_id="inc-rec-1",
        title="Auth unavailable",
        severity="CRITICAL",
        affected_services=["auth-svc"],
        started_at=now,
        detected_at=now,
    )
    inc_storage.save_incident(inc)

    inv = InvestigationRecord(
        investigation_id="inv-rec-1",
        incident_id="inc-rec-1",
        status="COMPLETED",
        rca_result=RCAInvestigationResult(
            incident_id="inc-rec-1",
            investigation_id="inv-rec-1",
            investigation_window=InvestigationWindow(start_time=now, end_time=now),
            primary_root_cause=RCACandidate(
                service_id="auth-svc",
                candidate_type="service_unavailability",
                classification="ROOT_CAUSE",
                score=85.0,
                confidence="HIGH",
                supporting_evidence_ids=["ev-1", "ev-2"],
                explanation="Service auth-svc is unavailable.",
            ),
            ranked_candidates=[
                RCACandidate(
                    service_id="auth-svc",
                    candidate_type="service_unavailability",
                    classification="ROOT_CAUSE",
                    score=85.0,
                    confidence="HIGH",
                    supporting_evidence_ids=["ev-1", "ev-2"],
                    explanation="Service auth-svc is unavailable.",
                )
            ],
            overall_confidence="HIGH",
        ),
    )
    inv_storage.save_investigation(inv)

    resp = client.post(
        "/api/v1/remediation/recommendations/generate",
        json={"incident_id": "inc-rec-1", "investigation_id": "inv-rec-1"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["total_count"] == 1
    assert data["recommendations"][0]["action_category"] == "SERVICE_RESTART"
    rec_id = data["recommendations"][0]["recommendation_id"]

    # Deduplication on repeated generate
    resp2 = client.post(
        "/api/v1/remediation/recommendations/generate",
        json={"incident_id": "inc-rec-1", "investigation_id": "inv-rec-1"},
    )
    assert resp2.status_code == 201
    assert resp2.json()["recommendations"][0]["recommendation_id"] == rec_id

    # List & get
    assert client.get("/api/v1/remediation/recommendations?incident_id=inc-rec-1").json()["returned_count"] == 1
    assert client.get(f"/api/v1/remediation/recommendations/{rec_id}").status_code == 200
    assert client.get("/api/v1/remediation/recommendations/rec-missing").status_code == 404
