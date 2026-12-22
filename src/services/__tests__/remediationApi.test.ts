import { describe, expect, it } from 'vitest';
import { http, HttpResponse } from 'msw';
import { remediationApi } from '../remediationApi';
import { server } from '../../test/msw/server';

describe('remediationApi', () => {
  it('lists recommendations with query parameters', async () => {
    let capturedUrl = '';
    server.use(
      http.get('*/api/v1/remediation/recommendations', ({ request }) => {
        capturedUrl = request.url;
        return HttpResponse.json({ items: [], total: 0, limit: 25, offset: 0 });
      }),
    );

    const res = await remediationApi.listRecommendations({
      status: 'PROPOSED',
      limit: 25,
    });

    expect(res.items).toEqual([]);
    expect(capturedUrl).toContain('status=PROPOSED');
    expect(capturedUrl).toContain('limit=25');
  });

  it('approves a request with POST and actor payload', async () => {
    let capturedMethod = '';
    let capturedBody: unknown = null;
    server.use(
      http.post('*/api/v1/remediation/approvals/app-001/approve', async ({ request }) => {
        capturedMethod = request.method;
        capturedBody = await request.json();
        return HttpResponse.json({
          approval_id: 'app-001',
          status: 'APPROVED',
        });
      }),
    );

    const res = await remediationApi.approve('app-001', 'sre-alice', 'Verified safe');
    expect(capturedMethod).toBe('POST');
    expect(capturedBody).toEqual({
      decision_by: 'sre-alice',
      reason: 'Verified safe',
    });
    expect(res.status).toBe('APPROVED');
  });

  it('throws descriptive error when API returns non-OK status', async () => {
    server.use(
      http.get('*/api/v1/remediation/approvals', () =>
        HttpResponse.json({ detail: 'Database unavailable' }, { status: 503 }),
      ),
    );

    await expect(remediationApi.listApprovals()).rejects.toThrow('Database unavailable');
  });
});
