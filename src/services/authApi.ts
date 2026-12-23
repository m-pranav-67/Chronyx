export type Role = 'ADMIN' | 'OPERATOR' | 'APPROVER' | 'VIEWER';

export type Permission =
  | 'users.read'
  | 'users.manage'
  | 'services.read'
  | 'services.manage'
  | 'telemetry.read'
  | 'telemetry.ingest'
  | 'incidents.read'
  | 'incidents.manage'
  | 'rca.read'
  | 'rca.investigate'
  | 'remediation.recommend'
  | 'remediation.assess_risk'
  | 'approvals.read'
  | 'approvals.create'
  | 'approvals.decide'
  | 'executions.read'
  | 'executions.execute'
  | 'recovery.read'
  | 'rollbacks.manage'
  | 'audit.read';

export interface UserPublic {
  user_id: string;
  username: string;
  display_name?: string | null;
  role: Role;
  is_admin: boolean;
  status: 'ACTIVE' | 'DISABLED';
  created_at: string;
  updated_at: string;
  last_login_at?: string | null;
}

export interface LoginResponse {
  user: UserPublic;
  expires_at: string;
}

const ALL_PERMISSIONS: Permission[] = [
  'users.read',
  'users.manage',
  'services.read',
  'services.manage',
  'telemetry.read',
  'telemetry.ingest',
  'incidents.read',
  'incidents.manage',
  'rca.read',
  'rca.investigate',
  'remediation.recommend',
  'remediation.assess_risk',
  'approvals.read',
  'approvals.create',
  'approvals.decide',
  'executions.read',
  'executions.execute',
  'recovery.read',
  'rollbacks.manage',
  'audit.read',
];

export const ROLE_PERMISSIONS: Record<Role, ReadonlySet<Permission>> = {
  ADMIN: new Set(ALL_PERMISSIONS),
  OPERATOR: new Set([
    'services.read',
    'services.manage',
    'telemetry.read',
    'telemetry.ingest',
    'incidents.read',
    'incidents.manage',
    'rca.read',
    'rca.investigate',
    'remediation.recommend',
    'remediation.assess_risk',
    'approvals.read',
    'approvals.create',
    'executions.read',
    'executions.execute',
    'recovery.read',
    'rollbacks.manage',
    'audit.read',
  ]),
  APPROVER: new Set([
    'services.read',
    'telemetry.read',
    'incidents.read',
    'rca.read',
    'approvals.read',
    'approvals.decide',
    'executions.read',
    'recovery.read',
    'audit.read',
  ]),
  VIEWER: new Set([
    'services.read',
    'telemetry.read',
    'incidents.read',
    'rca.read',
    'approvals.read',
    'executions.read',
    'recovery.read',
    'audit.read',
  ]),
};

export function hasPermission(role: Role | undefined, permission: Permission): boolean {
  if (!role) return false;
  return ROLE_PERMISSIONS[role]?.has(permission) ?? false;
}

export function getCsrfTokenFromCookie(): string | null {
  if (typeof document === 'undefined') return null;
  const match = document.cookie
    .split('; ')
    .find((row) => row.startsWith('chronyx_csrf='));
  return match ? decodeURIComponent(match.split('=')[1] ?? '') : null;
}

const API_BASE =
  (import.meta as unknown as { env?: Record<string, string> }).env?.VITE_API_BASE_URL ||
  'http://localhost:8000/api/v1';

async function authReq<T>(path: string, init?: RequestInit): Promise<T> {
  const method = (init?.method ?? 'GET').toUpperCase();
  const headers = new Headers(init?.headers);
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrf = getCsrfTokenFromCookie();
    if (csrf) headers.set('X-CSRF-Token', csrf);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
    credentials: 'include',
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Authentication request failed (${res.status})`);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const authApi = {
  login: (username: string, password: string) =>
    authReq<LoginResponse>('/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    }),
  logout: () => authReq<void>('/auth/logout', { method: 'POST' }),
  me: () => authReq<UserPublic>('/auth/me'),
};
