import { expect, test } from '@playwright/test';

test.describe('Navigation & Remediation Center Routing', () => {
  test('loads application and navigates across Remediation Center pages', async ({ page }) => {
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
    await page.goto('/dashboard');
    await expect(page).toHaveURL(/\/dashboard$/);

    // Navigate to Remediation Center via sidebar
    await page.getByRole('link', { name: 'Remediation' }).click();
    await expect(page).toHaveURL(/\/remediation$/);
    await expect(page.getByRole('heading', { name: 'Remediation Center' })).toBeVisible();

    // Navigate to Recommendations
    await page.goto('/remediation/recommendations');
    await expect(
      page.getByRole('heading', { name: 'Remediation Recommendations' }),
    ).toBeVisible();

    // Navigate to Approvals
    await page.goto('/remediation/approvals');
    await expect(page.getByRole('heading', { name: 'Approval Queue' })).toBeVisible();

    // Navigate to Executions
    await page.goto('/remediation/executions');
    await expect(page.getByRole('heading', { name: 'Execution Center' })).toBeVisible();

    // Navigate to Recovery
    await page.goto('/remediation/recovery');
    await expect(
      page.getByRole('heading', { name: 'Recovery & Rollback Center' }),
    ).toBeVisible();

    // Navigate to Rollbacks
    await page.goto('/remediation/rollbacks');
    await expect(
      page.getByRole('heading', { name: 'Recovery & Rollback Center' }),
    ).toBeVisible();
  });
});
