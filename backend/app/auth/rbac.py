"""Centralized Role-Based Access Control (RBAC) roles and granular permissions."""

from __future__ import annotations

from enum import Enum
from typing import Dict, FrozenSet


class Role(str, Enum):
    ADMIN = "ADMIN"
    OPERATOR = "OPERATOR"
    APPROVER = "APPROVER"
    VIEWER = "VIEWER"


class Permission(str, Enum):
    USERS_READ = "users.read"
    USERS_MANAGE = "users.manage"
    SERVICES_READ = "services.read"
    SERVICES_MANAGE = "services.manage"
    TELEMETRY_READ = "telemetry.read"
    TELEMETRY_INGEST = "telemetry.ingest"
    INCIDENTS_READ = "incidents.read"
    INCIDENTS_MANAGE = "incidents.manage"
    RCA_READ = "rca.read"
    RCA_INVESTIGATE = "rca.investigate"
    REMEDIATION_RECOMMEND = "remediation.recommend"
    REMEDIATION_ASSESS_RISK = "remediation.assess_risk"
    APPROVALS_READ = "approvals.read"
    APPROVALS_CREATE = "approvals.create"
    APPROVALS_DECIDE = "approvals.decide"
    EXECUTIONS_READ = "executions.read"
    EXECUTIONS_EXECUTE = "executions.execute"
    RECOVERY_READ = "recovery.read"
    ROLLBACKS_MANAGE = "rollbacks.manage"
    AUDIT_READ = "audit.read"


ROLE_PERMISSIONS: Dict[Role, FrozenSet[Permission]] = {
    Role.ADMIN: frozenset(Permission),
    Role.OPERATOR: frozenset(
        {
            Permission.SERVICES_READ,
            Permission.SERVICES_MANAGE,
            Permission.TELEMETRY_READ,
            Permission.TELEMETRY_INGEST,
            Permission.INCIDENTS_READ,
            Permission.INCIDENTS_MANAGE,
            Permission.RCA_READ,
            Permission.RCA_INVESTIGATE,
            Permission.REMEDIATION_RECOMMEND,
            Permission.REMEDIATION_ASSESS_RISK,
            Permission.APPROVALS_READ,
            Permission.APPROVALS_CREATE,
            Permission.EXECUTIONS_READ,
            Permission.EXECUTIONS_EXECUTE,
            Permission.RECOVERY_READ,
            Permission.ROLLBACKS_MANAGE,
            Permission.AUDIT_READ,
        }
    ),
    Role.APPROVER: frozenset(
        {
            Permission.SERVICES_READ,
            Permission.TELEMETRY_READ,
            Permission.INCIDENTS_READ,
            Permission.RCA_READ,
            Permission.APPROVALS_READ,
            Permission.APPROVALS_DECIDE,
            Permission.EXECUTIONS_READ,
            Permission.RECOVERY_READ,
            Permission.AUDIT_READ,
        }
    ),
    Role.VIEWER: frozenset(
        {
            Permission.SERVICES_READ,
            Permission.TELEMETRY_READ,
            Permission.INCIDENTS_READ,
            Permission.RCA_READ,
            Permission.APPROVALS_READ,
            Permission.EXECUTIONS_READ,
            Permission.RECOVERY_READ,
            Permission.AUDIT_READ,
        }
    ),
}


def get_permissions_for_role(role: Role) -> FrozenSet[Permission]:
    """Return the immutable set of permissions granted to a role."""
    return ROLE_PERMISSIONS.get(role, frozenset())
