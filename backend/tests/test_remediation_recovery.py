"""Tests for Phase 4 Milestone 5 recovery verification and rollback tracking."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.api.remediation import get_recovery_engine
from app.core.config import Settings
from app.core.database import inventory_store
from app.main import app
from app.remediation.execution.models import ExecutionMode, ExecutionRequest, ExecutionStatus
from app.remediation.execution.storage import ExecutionStorage, get_execution_storage
from app.remediation.models import RemediationRecommendation
from app.remediation.recommendation_storage import (
    RecommendationStorage,
    get_recommendation_storage,
)
from app.remediation.recovery.engine import RecoveryVerificationEngine
from app.remediation.recovery.storage import RecoveryStorage, get_recovery_storage
from app.schemas.service import Service
from app.telemetry.health_evaluator import RuntimeHealthEvaluator
from app.telemetry.models import MetricSample
from app.telemetry.rules import HealthRules
from app.telemetry.storage import TelemetryStorage


@pytest.fixture()
def recov_env(tmp_path: Path):
    db_file = tmp_path / "recovery.db"
    tel_storage = TelemetryStorage(db_path=db_file, wal_mode=True)
    rec_storage = RecommendationStorage(db_path=db_file, wal_mode=True)
    exec_storage = ExecutionStorage(db_path=db_file, wal_mode=True)
    recov_storage = RecoveryStorage(db_path=db_file, wal_mode=True)
    settings = Settings(telemetry_db_path=str(db_file))

    inventory_store.set_services([Service(id="auth-svc", name="Auth")])
    evaluator = RuntimeHealthEvaluator(
        storage=tel_storage,
        inventory_store=inventory_store,
        rules=HealthRules.from_settings(settings),
    )
    engine = RecoveryVerificationEngine(
        recovery_storage=recov_storage,
        exec_storage=exec_storage,
        rec_storage=rec_storage,
        health_evaluator=evaluator,
    )

    rec = RemediationRecommendation(
        recommendation_id="rec-v-1",
        incident_id="inc-1",
        investigation_id="inv-1",
        target_service_id="auth-svc",
        action_category="SERVICE_RESTART",
        title="Restart auth-svc",
        description="Restart",
        supporting_evidence_ids=["ev-1"],
        expected_outcome="Recovers",
        reversibility="REVERSIBLE",
        confidence="HIGH",
    )
    rec_storage.save_recommendation(rec)

    app.dependency_overrides[get_recommendation_storage] = lambda: rec_storage
    app.dependency_overrides[get_execution_storage] = lambda: exec_storage
    app.dependency_overrides[get_recovery_storage] = lambda: recov_storage
    app.dependency_overrides[get_recovery_engine] = lambda: engine

    client = TestClient(app)
    yield client, tel_storage, exec_storage
    app.dependency_overrides.clear()
    inventory_store.clear()


def test_recovery_verification_and_rollback_tracking(recov_env) -> None:
    from app.api.auth import get_current_user
    from app.auth.models import UserPublic, UserStatus
    from app.auth.rbac import Role

    now_auth = datetime.now(timezone.utc)
    app.dependency_overrides[get_current_user] = lambda: UserPublic(
        user_id="usr-op",
        username="sre-op",
        role=Role.OPERATOR,
        is_admin=False,
        status=UserStatus.ACTIVE,
        created_at=now_auth,
        updated_at=now_auth,
    )
    client, tel_storage, exec_storage = recov_env
    now = datetime.now(timezone.utc)

    # 1. Simulation execution never claims RECOVERED
    sim_exec = ExecutionRequest(
        execution_id="exec-sim",
        recommendation_id="rec-v-1",
        approval_id="apr-1",
        risk_assessment_id="risk-1",
        target_service_id="auth-svc",
        action_category="SERVICE_RESTART",
        execution_mode=ExecutionMode.SIMULATION,
        requested_by="sre",
        status=ExecutionStatus.SIMULATED,
        idempotency_key="k1",
        approved_payload_hash="h1",
    )
    exec_storage.save_execution(sim_exec)
    v_sim = client.post("/api/v1/remediation/executions/exec-sim/verify-recovery")
    assert v_sim.status_code == 201
    assert v_sim.json()["verification_status"] == "INCONCLUSIVE"

    # 2. Controlled execution with fresh HEALTHY telemetry -> RECOVERED
    ctrl_exec = ExecutionRequest(
        execution_id="exec-ctrl",
        recommendation_id="rec-v-1",
        approval_id="apr-1",
        risk_assessment_id="risk-1",
        target_service_id="auth-svc",
        action_category="SERVICE_RESTART",
        execution_mode=ExecutionMode.CONTROLLED,
        requested_by="sre",
        status=ExecutionStatus.SUCCEEDED,
        idempotency_key="k2",
        approved_payload_hash="h1",
    )
    exec_storage.save_execution(ctrl_exec)
    tel_storage.store_metric_samples(
        [
            MetricSample(
                id="m-ok",
                service_id="auth-svc",
                metric_name="cpu.utilization",
                metric_value=20.0,
                unit="%",
                timestamp=datetime.now(timezone.utc) - timedelta(seconds=1),
            )
        ]
    )
    v_ok = client.post("/api/v1/remediation/executions/exec-ctrl/verify-recovery")
    assert v_ok.status_code == 201
    assert v_ok.json()["verification_status"] == "RECOVERED"

    # 3. Rollback recommendation & approval requirement
    rbk = client.post(
        "/api/v1/remediation/executions/exec-ctrl/rollback-recommendations",
        json={"reason": "Post-change latency spike"},
    )
    assert rbk.status_code == 201
    rbk_id = rbk.json()["rollback_id"]
    assert rbk.json()["rollback_status"] == "RECOMMENDED"

    # Approving without approval_id fails (409)
    assert (
        client.patch(
            f"/api/v1/remediation/rollbacks/{rbk_id}/status",
            json={"status": "APPROVED", "actor": "lead", "reason": "ok"},
        ).status_code
        == 409
    )

    # Combined summary
    summary = client.get("/api/v1/remediation/recommendations/rec-v-1/recovery-summary").json()
    assert len(summary["verifications"]) == 2
    assert len(summary["rollbacks"]) == 1
