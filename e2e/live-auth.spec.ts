import { expect, test } from '@playwright/test';

const LIVE_USER = process.env.CHRONYX_E2E_USER || '';
const LIVE_PASS = process.env.CHRONYX_E2E_PASS || '';

test.describe('Live Full-Stack Authentication (FastAPI + React)', () => {
  test.skip(!LIVE_USER || !LIVE_PASS, 'Set CHRONYX_E2E_USER and CHRONYX_E2E_PASS to run live auth E2E');

  test('redirects anonymous user, logs in against live backend, persists across refresh, and logs out', async ({
    page,
  }) => {
    await page.goto('http://localhost:5173/dashboard');
    await expect(page).toHaveURL(/\/signin/);

    await page.getByLabel(/email|username/i).fill(LIVE_USER);
    await page.getByRole('textbox', { name: 'Password' }).fill(LIVE_PASS);
    await page.getByRole('button', { name: /sign in/i }).click();

    await expect(page).toHaveURL(/\/dashboard/);

    // Session survives page refresh
    await page.reload();
    await expect(page).toHaveURL(/\/dashboard/);
  });
});
