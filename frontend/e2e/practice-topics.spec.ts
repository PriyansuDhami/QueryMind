import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';

test.beforeEach(async ({ context }) => {
  const response = await context.request.post('/api/auth/register', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'Topic learner', email: `topics-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') } });
  expect(response.status()).toBe(201);
});

test('every listed topic has seven exercises and a new date exercise grades through the UI', async ({ page, context }) => {
  const bank = await (await context.request.get('/api/practice')).json();
  const counts = new Map<string, number>();
  bank.forEach((question: { topics: string[] }) => question.topics.forEach(topic => counts.set(topic, (counts.get(topic) || 0) + 1)));
  expect(Math.min(...counts.values())).toBeGreaterThanOrEqual(7);
  await page.goto('/practice');
  await expect(page.getByRole('combobox', { name: 'Practice topic' })).toBeEnabled();
  await page.getByRole('combobox', { name: 'Practice topic' }).selectOption('YEAR');
  await expect(page.locator('.challenge-row')).toHaveCount(counts.get('YEAR')!);
  await page.getByRole('button', { name: /YEAR practice: every order/ }).click();
  await expect(page.getByRole('heading', { name: 'YEAR practice: every order', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Use plain text editor', exact: true }).click();
  await page.getByRole('textbox', { name: 'SQL editor', exact: true }).fill('SELECT id,YEAR(order_date) AS year_part FROM orders ORDER BY id');
  await page.getByRole('button', { name: 'Run query', exact: true }).click();
  await expect(page.getByText('Sample result matches', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Submit answer', exact: true }).click();
  await expect(page.getByText('4 / 4 datasets passed')).toBeVisible();
  await page.getByRole('button', { name: 'All challenges', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Practice topic' })).toHaveValue('YEAR');
  await expect(page.locator('.challenge-row').filter({ hasText: 'YEAR practice: every order' })).toContainText('Solved');
});

test('topic, difficulty and search filters reset cleanly and pagination stays usable on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/practice');
  await expect(page.locator('.challenge-row')).toHaveCount(20);
  await page.getByRole('button', { name: 'Next page', exact: true }).click();
  await expect(page.getByLabel('Current question page')).toContainText('2 /');
  await page.getByRole('combobox', { name: 'Practice topic' }).selectOption('LOWER');
  await expect(page.locator('.challenge-row')).toHaveCount(7);
  await page.getByLabel('Search challenges').fill('customer');
  await expect(page.locator('.challenge-row')).toHaveCount(3);
  await page.getByRole('button', { name: 'Hard', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'No matching challenges', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Reset filters', exact: true }).click();
  await expect(page.getByRole('combobox', { name: 'Practice topic' })).toHaveValue('');
  await expect(page.locator('.challenge-row')).toHaveCount(20);
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
});
