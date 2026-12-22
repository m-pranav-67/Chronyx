"""Allowlisted remediation execution adapters."""

from abc import ABC, abstractmethod
from typing import Dict, List

from app.remediation.execution.models import ExecutionMode, ExecutionRequest


class RemediationAdapter(ABC):
    """Base interface for controlled remediation adapters."""

    adapter_id: str
    supported_actions: List[str]
    supported_modes: List[ExecutionMode]
    reversible: bool = True
    supports_idempotency: bool = True
    timeout_seconds: float = 10.0
    enabled: bool = False

    @abstractmethod
    def execute(self, request: ExecutionRequest) -> Dict[str, object]:
        """Execute or simulate the allowlisted remediation action."""


class SimulationAdapter(RemediationAdapter):
    """Default safe dry-run adapter; never modifies external infrastructure."""

    adapter_id = "simulation-adapter"
    supported_actions = [
        "SERVICE_RESTART",
        "SERVICE_SCALE",
        "DEPENDENCY_INVESTIGATION",
        "CONFIGURATION_RESTORE",
        "RESOURCE_RECOVERY",
        "MANUAL_INVESTIGATION",
    ]
    supported_modes = [ExecutionMode.SIMULATION]
    reversible = True
    supports_idempotency = True
    timeout_seconds = 5.0
    enabled = True

    def execute(self, request: ExecutionRequest) -> Dict[str, object]:
        return {
            "simulated": True,
            "action_category": request.action_category,
            "target_service_id": request.target_service_id,
            "summary": (
                f"[SIMULATION] Validated '{request.action_category}' for "
                f"'{request.target_service_id}'. No external infrastructure was modified."
            ),
            "side_effects": [f"Hypothetical {request.action_category} on {request.target_service_id}"],
        }


class ControlledAdapter(RemediationAdapter):
    """Extension point for future controlled execution (disabled by default)."""

    adapter_id = "controlled-adapter"
    supported_actions = ["SERVICE_RESTART", "SERVICE_SCALE"]
    supported_modes = [ExecutionMode.CONTROLLED]
    reversible = True
    supports_idempotency = True
    timeout_seconds = 10.0
    enabled = False

    def execute(self, request: ExecutionRequest) -> Dict[str, object]:
        if not self.enabled:
            raise RuntimeError("ControlledAdapter is disabled in this environment.")
        return {
            "simulated": False,
            "action_category": request.action_category,
            "target_service_id": request.target_service_id,
            "summary": f"Executed '{request.action_category}' on '{request.target_service_id}'.",
            "side_effects": [],
        }


class AdapterRegistry:
    """Registry of allowlisted remediation adapters."""

    def __init__(self) -> None:
        self._adapters: Dict[str, RemediationAdapter] = {}
        self.register(SimulationAdapter())
        self.register(ControlledAdapter())

    def register(self, adapter: RemediationAdapter) -> None:
        self._adapters[adapter.adapter_id] = adapter

    def get(self, adapter_id: str) -> RemediationAdapter | None:
        return self._adapters.get(adapter_id)
