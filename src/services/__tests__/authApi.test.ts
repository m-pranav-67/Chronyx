import { describe, expect, it } from 'vitest';
import { http, HttpResponse } from 'msw';
import { authApi, hasPermission } from '../authApi';
import { server } from '../../test/msw/server';

describe('authApi & RBAC permissions', () => {
  it('logs in and restores session via /auth/me', async () => {
    const mockUser = {
      user_id: 'usr-1',
      username: 'sre_op',
      role: 'OPERATOR' as const,
      is_admin: false,
      status: 'ACTIVE' as const,
      created_at: '2026-12-23T00:00:00Z',
      updated_at: '2026-12-23T00:00:00Z',
    };

    server.use(
      http.post('*/api/v1/auth/login', () =>
        HttpResponse.json({ user: mockUser, expires_at: '2026-12-23T08:00:00Z' }),
      ),
      http.get('*/api/v1/auth/me', () => HttpResponse.json(mockUser)),
    );

    const loginRes = await authApi.login('sre_op', 'Secret!123');
    expect(loginRes.user.username).toBe('sre_op');

    const meRes = await authApi.me();
    expect(meRes.user_id).toBe('usr-1');
  });

  it('sends X-CSRF-Token on logout when chronyx_csrf cookie is set', async () => {
    document.cookie = 'chronyx_csrf=csrf-abc-123; path=/';
    let capturedCsrf: string | null = null;
    server.use(
      http.post('*/api/v1/auth/logout', ({ request }) => {
        capturedCsrf = request.headers.get('x-csrf-token');
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await authApi.logout();
    expect(capturedCsrf).toBe('csrf-abc-123');
  });

  it('throws on 401 login failure', async () => {
    server.use(
      http.post('*/api/v1/auth/login', () =>
        HttpResponse.json({ detail: 'Invalid username or password.' }, { status: 401 }),
      ),
    );

    await expect(authApi.login('bad', 'creds')).rejects.toThrow('Invalid username or password.');
  });

  it('enforces role-to-permission mapping', () => {
    expect(hasPermission('ADMIN', 'users.manage')).toBe(true);
    expect(hasPermission('OPERATOR', 'approvals.create')).toBe(true);
    expect(hasPermission('OPERATOR', 'approvals.decide')).toBe(false);
    expect(hasPermission('APPROVER', 'approvals.decide')).toBe(true);
    expect(hasPermission('APPROVER', 'executions.execute')).toBe(false);
    expect(hasPermission('VIEWER', 'approvals.create')).toBe(false);
    expect(hasPermission('VIEWER', 'services.read')).toBe(true);
  });
});
