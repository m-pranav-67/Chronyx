"""Controlled remediation execution service with preflight and idempotency."""

from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from datetime import datetime, timezone
from typing import Dict, List, Optional
import uuid

from app.core.database import InventoryStore
from app.remediation.approval_service import ApprovalService
from app.remediation.approval_storage import ApprovalStorage
from app.remediation.execution.adapters import AdapterRegistry
from app.remediation.execution.models import (
    CreateExecutionRequest,
    ExecutionAuditEvent,
    ExecutionMode,
    ExecutionRequest,
    ExecutionResult,
    ExecutionStatus,
    PreflightCheckResult,
)
from app.remediation.execution.storage import ExecutionStorage
from app.remediation.recommendation_storage import RecommendationStorage
from app.remediation.risk_engine import RiskStorage


class ExecutionNotFoundError(LookupError):
    """Raised when an execution ID is not found."""


class ExecutionConflictError(ValueError):
    """Raised when authorization, preflight, or state transition fails."""


class ExecutionService:
    """Manages controlled remediation execution lifecycle."""

    def __init__(
        self,
        exec_storage: ExecutionStorage,
        rec_storage: RecommendationStorage,
        risk_storage: RiskStorage,
        approval_storage: ApprovalStorage,
        approval_service: ApprovalService,
        inventory_store: InventoryStore,
        adapter_registry: Optional[AdapterRegistry] = None,
    ) -> None:
        self.exec_storage = exec_storage
        self.rec_storage = rec_storage
        self.risk_storage = risk_storage
        self.approval_storage = approval_storage
        self.approval_service = approval_service
        self.inventory_store = inventory_store
        self.adapter_registry = adapter_registry or AdapterRegistry()

    def create_execution(self, payload: CreateExecutionRequest) -> ExecutionRequest:
        """Queue an execution request after verifying active authorization."""
        if payload.idempotency_key:
            existing = self.exec_storage.get_by_idempotency_key(payload.idempotency_key)
            if existing is not None:
                return existing

        auth = self.approval_service.check_authorization(payload.recommendation_id)
        if not auth.authorized or not auth.approval_id:
            raise ExecutionConflictError(f"Authorization failed: {auth.reason}")

        rec = self.rec_storage.get_recommendation(payload.recommendation_id)
        risk = self.risk_storage.get_by_recommendation(payload.recommendation_id)
        apr = self.approval_storage.get_approval(auth.approval_id)
        if rec is None or risk is None or apr is None:
            raise ExecutionConflictError("Missing recommendation, risk assessment, or approval.")

        now = datetime.now(timezone.utc)
        idem_key = payload.idempotency_key or f"idem-{uuid.uuid4().hex[:12]}"
        req = ExecutionRequest(
            recommendation_id=rec.recommendation_id,
            approval_id=apr.approval_id,
            risk_assessment_id=risk.assessment_id,
            target_service_id=rec.target_service_id,
            action_category=rec.action_category,
            execution_mode=payload.execution_mode,
            requested_by=payload.requested_by.strip(),
            requested_at=now,
            status=ExecutionStatus.QUEUED,
            idempotency_key=idem_key,
            approved_payload_hash=apr.payload_hash,
            adapter_id=payload.adapter_id,
            created_at=now,
            updated_at=now,
        )
        self.exec_storage.save_execution(req)
        self.exec_storage.add_audit_event(
            ExecutionAuditEvent(
                execution_id=req.execution_id,
                event_type="QUEUED",
                actor=req.requested_by,
                timestamp=now,
                reason=f"Execution queued in {req.execution_mode.value} mode.",
            )
        )
        return req

    def _run_preflight(self, req: ExecutionRequest) -> PreflightCheckResult:
        checks: Dict[str, bool] = {}
        failures: List[str] = []

        rec = self.rec_storage.get_recommendation(req.recommendation_id)
        checks["recommendation_exists"] = rec is not None and rec.status == "PROPOSED"
        if not checks["recommendation_exists"]:
            failures.append("Recommendation missing or not PROPOSED.")

        risk = self.risk_storage.get_by_recommendation(req.recommendation_id)
        checks["risk_assessment_exists"] = risk is not None
        if not checks["risk_assessment_exists"]:
            failures.append("Risk assessment missing.")

        auth = self.approval_service.check_authorization(req.recommendation_id)
        checks["authorization_valid"] = auth.authorized and auth.approval_id == req.approval_id
        if not checks["authorization_valid"]:
            failures.append(f"Authorization invalid: {auth.reason}")

        checks["target_service_in_inventory"] = (
            self.inventory_store.get_service(req.target_service_id) is not None
        )
        if not checks["target_service_in_inventory"]:
            failures.append(f"Target service '{req.target_service_id}' not in inventory.")

        adapter = self.adapter_registry.get(req.adapter_id)
        checks["adapter_registered"] = adapter is not None
        if adapter is None:
            failures.append(f"Adapter '{req.adapter_id}' is not registered.")
        else:
            checks["adapter_supports_action"] = req.action_category in adapter.supported_actions
            if not checks["adapter_supports_action"]:
                failures.append(f"Adapter '{req.adapter_id}' does not support '{req.action_category}'.")

            checks["adapter_supports_mode"] = req.execution_mode in adapter.supported_modes
            if not checks["adapter_supports_mode"]:
                failures.append(f"Adapter '{req.adapter_id}' does not support '{req.execution_mode.value}'.")

            checks["adapter_enabled"] = adapter.enabled
            if not checks["adapter_enabled"]:
                failures.append(f"Adapter '{req.adapter_id}' is disabled.")

        if rec is not None:
            checks["reversibility_allowed"] = rec.reversibility in ("REVERSIBLE", "PARTIALLY_REVERSIBLE")
            if not checks["reversibility_allowed"]:
                failures.append(f"Reversibility '{rec.reversibility}' is not permitted for execution.")

        if risk is not None and req.execution_mode == ExecutionMode.CONTROLLED:
            checks["risk_policy_allows_controlled"] = risk.risk_level in ("LOW", "MODERATE")
            if not checks["risk_policy_allows_controlled"]:
                failures.append(f"Risk level '{risk.risk_level}' is restricted to SIMULATION mode.")

        return PreflightCheckResult(
            passed=len(failures) == 0,
            checks=checks,
            failures=failures,
        )

    def run_execution(self, execution_id: str) -> ExecutionResult:
        """Run preflight validation and execute through the selected adapter."""
        req = self.exec_storage.get_execution(execution_id)
        if req is None:
            raise ExecutionNotFoundError(f"Execution '{execution_id}' not found.")

        if req.status != ExecutionStatus.QUEUED:
            existing_res = self.exec_storage.get_result(execution_id)
            if existing_res is not None:
                return existing_res
            raise ExecutionConflictError(f"Execution '{execution_id}' is in status '{req.status.value}'.")

        started = datetime.now(timezone.utc)
        req.status = ExecutionStatus.VALIDATING
        req.updated_at = started
        self.exec_storage.save_execution(req)

        preflight = self._run_preflight(req)
        req.preflight_result = preflight
        if not preflight.passed:
            req.status = ExecutionStatus.REJECTED
            req.updated_at = datetime.now(timezone.utc)
            self.exec_storage.save_execution(req)
            res = ExecutionResult(
                execution_id=req.execution_id,
                status=ExecutionStatus.REJECTED,
                started_at=started,
                completed_at=req.updated_at,
                adapter_id=req.adapter_id,
                execution_mode=req.execution_mode,
                output_summary="Preflight validation failed.",
                error_code="PREFLIGHT_FAILED",
                error_message="; ".join(preflight.failures),
                verification_required=False,
            )
            self.exec_storage.save_result(res)
            self.exec_storage.add_audit_event(
                ExecutionAuditEvent(
                    execution_id=req.execution_id,
                    event_type="REJECTED",
                    actor="preflight",
                    timestamp=req.updated_at,
                    reason=res.error_message or "Preflight failed",
                )
            )
            return res

        adapter = self.adapter_registry.get(req.adapter_id)
        assert adapter is not None

        req.status = ExecutionStatus.RUNNING
        req.updated_at = datetime.now(timezone.utc)
        self.exec_storage.save_execution(req)

        try:
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(adapter.execute, req)
                output = future.result(timeout=adapter.timeout_seconds)

            final_status = (
                ExecutionStatus.SIMULATED
                if req.execution_mode == ExecutionMode.SIMULATION
                else ExecutionStatus.SUCCEEDED
            )
            completed = datetime.now(timezone.utc)
            req.status = final_status
            req.updated_at = completed
            self.exec_storage.save_execution(req)

            res = ExecutionResult(
                execution_id=req.execution_id,
                status=final_status,
                started_at=started,
                completed_at=completed,
                adapter_id=req.adapter_id,
                execution_mode=req.execution_mode,
                output_summary=str(output.get("summary", "Execution completed.")),
                structured_result=output,
                side_effects=list(output.get("side_effects", [])),  # type: ignore[arg-type]
                verification_required=True,
            )
            self.exec_storage.save_result(res)
            self.exec_storage.add_audit_event(
                ExecutionAuditEvent(
                    execution_id=req.execution_id,
                    event_type=final_status.value,
                    actor=req.adapter_id,
                    timestamp=completed,
                    reason=res.output_summary,
                )
            )
            return res
        except FuturesTimeoutError:
            completed = datetime.now(timezone.utc)
            req.status = ExecutionStatus.TIMED_OUT
            req.updated_at = completed
            self.exec_storage.save_execution(req)
            res = ExecutionResult(
                execution_id=req.execution_id,
                status=ExecutionStatus.TIMED_OUT,
                started_at=started,
                completed_at=completed,
                adapter_id=req.adapter_id,
                execution_mode=req.execution_mode,
                output_summary="Adapter execution timed out.",
                error_code="ADAPTER_TIMEOUT",
                error_message=f"Timed out after {adapter.timeout_seconds}s.",
                verification_required=True,
            )
            self.exec_storage.save_result(res)
            self.exec_storage.add_audit_event(
                ExecutionAuditEvent(
                    execution_id=req.execution_id,
                    event_type="TIMED_OUT",
                    actor=req.adapter_id,
                    timestamp=completed,
                    reason=res.error_message or "Timeout",
                )
            )
            return res
        except Exception as exc:
            completed = datetime.now(timezone.utc)
            req.status = ExecutionStatus.FAILED
            req.updated_at = completed
            self.exec_storage.save_execution(req)
            res = ExecutionResult(
                execution_id=req.execution_id,
                status=ExecutionStatus.FAILED,
                started_at=started,
                completed_at=completed,
                adapter_id=req.adapter_id,
                execution_mode=req.execution_mode,
                output_summary="Adapter execution failed.",
                error_code="ADAPTER_ERROR",
                error_message=str(exc),
                verification_required=True,
            )
            self.exec_storage.save_result(res)
            self.exec_storage.add_audit_event(
                ExecutionAuditEvent(
                    execution_id=req.execution_id,
                    event_type="FAILED",
                    actor=req.adapter_id,
                    timestamp=completed,
                    reason=str(exc),
                )
            )
            return res

    def cancel_execution(self, execution_id: str, actor: str = "operator") -> ExecutionRequest:
        req = self.exec_storage.get_execution(execution_id)
        if req is None:
            raise ExecutionNotFoundError(f"Execution '{execution_id}' not found.")
        if req.status != ExecutionStatus.QUEUED:
            raise ExecutionConflictError(f"Cannot cancel execution in status '{req.status.value}'.")
        now = datetime.now(timezone.utc)
        req.status = ExecutionStatus.CANCELLED
        req.updated_at = now
        self.exec_storage.save_execution(req)
        self.exec_storage.add_audit_event(
            ExecutionAuditEvent(
                execution_id=req.execution_id,
                event_type="CANCELLED",
                actor=actor,
                timestamp=now,
                reason="Execution cancelled before running.",
            )
        )
        return req
