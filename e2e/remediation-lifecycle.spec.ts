import { expect, test } from '@playwright/test';

test.describe('Remediation End-to-End Workflows', () => {
  test('renders all remediation pages in real browser', async ({ page }) => {
    await page.route('**/api/v1/auth/me', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          user_id: 'usr-e2e',
          username: 'e2e_admin',
          role: 'ADMIN',
          is_admin: true,
          status: 'ACTIVE',
          created_at: '2026-12-23T00:00:00Z',
          updated_at: '2026-12-23T00:00:00Z',
        }),
      }),
    );
    await page.goto('/remediation');
    await expect(page.getByRole('heading', { name: 'Remediation Center' })).toBeVisible();

    await page.goto('/remediation/recommendations');
    await expect(
      page.getByRole('heading', { name: 'Remediation Recommendations' }),
    ).toBeVisible();

    await page.goto('/remediation/approvals');
    await expect(page.getByRole('heading', { name: 'Approval Queue' })).toBeVisible();

    await page.goto('/remediation/executions');
    await expect(page.getByRole('heading', { name: 'Execution Center' })).toBeVisible();

    await page.goto('/remediation/recovery');
    await expect(
      page.getByRole('heading', { name: 'Recovery & Rollback Center' }),
    ).toBeVisible();
  });
});
