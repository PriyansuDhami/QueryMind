import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';
import { mkdirSync } from 'node:fs';
import { createMapDatabase } from './map-helpers';

test.beforeEach(async ({ context }) => {
  const response = await context.request.post('/api/auth/register', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'Mobile student', email: `mobile-review-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') } });
  expect(response.status()).toBe(201);
});

test('phone navigation has reachable controls, closes by keyboard and works at 320px', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await expect(page.getByText('SQLITE · Connected')).not.toBeVisible();
  const quick = page.getByRole('navigation', { name: 'Quick navigation' });
  await expect(quick).toBeVisible();
  const menu = page.getByRole('button', { name: 'Open navigation', exact: true });
  expect((await menu.boundingBox())!.height).toBeGreaterThanOrEqual(44);
  await menu.click();
  await expect(page.getByRole('button', { name: 'Close navigation', exact: true })).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(menu).toBeFocused();
  await expect(menu).toHaveAttribute('aria-expanded', 'false');
  await quick.getByRole('link', { name: 'SQL', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'SQL Workspace', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Database explorer', exact: true })).toBeVisible();
  await expect(page.locator('.assistant-aside')).not.toBeVisible();
  await expect(page.getByRole('button', { name: 'Review & run', exact: true })).toBeVisible();
  mkdirSync('../.tools/mobile-review', { recursive: true });
  for (const width of [320, 390]) {
    await page.setViewportSize({ width, height: 844 });
    for (const [label, heading] of [['Home', 'Dashboard'], ['Practice', 'SQL Practice'], ['Study', 'Study Notes']]) {
      await quick.getByRole('link', { name: label, exact: true }).click();
      await expect(page.getByRole('heading', { name: heading, exact: true })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    }
  }
  await page.getByRole('button', { name: 'Switch to light theme', exact: true }).click();
  await quick.getByRole('link', { name: 'Home', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await page.screenshot({ path: '../.tools/mobile-review/dashboard-light.png', fullPage: true });
  await menu.click();
  await page.getByRole('button', { name: 'Account settings', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Workspace settings', exact: true })).toBeVisible();
  await expect(menu).toHaveAttribute('aria-expanded', 'false');
  expect(await page.evaluate(() => document.body.style.overflow)).not.toBe('hidden');
});

test('map shows only the selected personal schema and uses a readable table list on phones', async ({ page, context }) => {
  const university = await createMapDatabase(context.request, 'My University', ['CREATE TABLE students(id INTEGER PRIMARY KEY, name TEXT)', 'CREATE TABLE courses(id INTEGER PRIMARY KEY, student_id INTEGER REFERENCES students(id))']);
  const work = await createMapDatabase(context.request, 'My Work', ['CREATE TABLE payroll(id INTEGER PRIMARY KEY, amount INTEGER)']);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/map');
  await expect(page.getByRole('heading', { name: 'Choose your database', exact: true })).toBeVisible();
  await expect(page.locator('.schema-node')).toHaveCount(0);
  await page.getByRole('combobox', { name: 'Map database' }).selectOption(university.id);
  await expect(page.locator('.map-table-card')).toHaveCount(2);
  await expect(page.locator('.map-table-list')).toContainText('students');
  await expect(page.locator('.map-table-list')).not.toContainText('payroll');
  await expect(page.locator('.map-table-list')).not.toContainText('customers');
  await page.locator('.map-table-card summary').filter({ hasText: 'main.students' }).click();
  await expect(page.locator('.map-table-columns').getByText('name', { exact: true })).toBeVisible();
  await page.screenshot({ path: '../.tools/mobile-review/map-tables.png', fullPage: true });
  await page.getByRole('button', { name: 'Diagram', exact: true }).click();
  await expect(page.locator('.schema-node')).toHaveCount(2);
  await page.getByRole('combobox', { name: 'Active database' }).selectOption(work.id);
  await expect(page.locator('.schema-node')).toHaveCount(1);
  await expect(page.locator('.schema-node')).toContainText('payroll');
  await expect(page.locator('.schema-node')).not.toContainText('students');
  const connections = await (await context.request.get('/api/connections')).json();
  await page.getByRole('combobox', { name: 'Active database' }).selectOption(connections[0].id);
  await expect(page.getByRole('heading', { name: 'Choose your database' })).toBeVisible();
  await expect(page.locator('.schema-node')).toHaveCount(0);
});

test('empty personal databases and failed schema loads show useful recovery states', async ({ page, context }) => {
  const empty = await createMapDatabase(context.request, 'Empty database', []);
  await page.goto('/map');
  await page.getByRole('combobox', { name: 'Map database' }).selectOption(empty.id);
  await expect(page.getByRole('heading', { name: 'No tables yet', exact: true })).toBeVisible();
  await expect(page.getByRole('link', { name: 'Design a table', exact: true })).toHaveAttribute('href', '/designer');
  const endpoint = `**/api/schema?database_id=${empty.id}`;
  await page.route(endpoint, route => route.fulfill({ status: 503, contentType: 'application/json', body: JSON.stringify({ detail: 'Database temporarily unavailable.' }) }), { times: 1 });
  await page.getByRole('button', { name: 'Refresh schema', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Schema unavailable', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Retry', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'No tables yet', exact: true })).toBeVisible();
});
