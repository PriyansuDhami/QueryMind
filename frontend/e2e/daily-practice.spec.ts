import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';

test('daily question opens, runs, grades, persists and appears in its archive', async ({ page, context }) => {
  const response = await context.request.post('/api/auth/register', {
    headers: { 'X-QueryMind-Request': '1' },
    data: { name: 'Daily learner', email: `daily-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') },
  });
  expect(response.status()).toBe(201);
  const daily = await (await context.request.get('/api/practice/daily')).json();
  expect(daily.timezone).toBe('Asia/Kolkata');
  expect(daily.question).toBeTruthy();
  await page.goto('/practice');
  const card = page.getByRole('region', { name: 'Daily question' });
  await expect(card).toContainText(daily.question.title);
  await card.getByRole('button', { name: 'Solve daily question', exact: true }).click();
  await expect(page.getByRole('heading', { name: daily.question.title, exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Show hint', exact: true }).click();
  await page.getByRole('button', { name: 'Show solution', exact: true }).click();
  const reference = page.locator('.solution pre');
  await expect(reference).toBeVisible();
  await page.getByRole('button', { name: 'Use plain text editor', exact: true }).click();
  await page.getByRole('textbox', { name: 'SQL editor', exact: true }).fill((await reference.textContent())!);
  await page.getByRole('button', { name: 'Run query', exact: true }).click();
  await expect(page.locator('.practice-editor table')).toBeVisible();
  await page.getByRole('button', { name: 'Submit answer', exact: true }).click();
  await expect(page.getByText('4 / 4 datasets passed')).toBeVisible();
  await page.getByRole('button', { name: 'All challenges', exact: true }).click();
  await expect(card.getByRole('button', { name: 'Review daily question', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Daily', exact: true }).click();
  const row = page.locator('.challenge-row').filter({ hasText: daily.question.title });
  await expect(row).toContainText('Solved');
  await page.reload();
  await expect(card.getByRole('button', { name: 'Review daily question', exact: true })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});
