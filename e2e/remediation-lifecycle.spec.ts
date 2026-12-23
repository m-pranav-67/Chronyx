import { expect, test } from '@playwright/test';

test.describe('Remediation End-to-End Workflows', () => {
  test('renders all remediation pages in real browser', async ({ page }) => {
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
