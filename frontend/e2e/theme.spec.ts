import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';
import { mkdirSync } from 'node:fs';

test('light theme persists and covers workspace, editor, map, practice, study and settings', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const response = await context.request.post('/api/auth/register', {
    headers: { 'X-QueryMind-Request': '1' },
    data: { name: 'Theme reviewer', email: `theme-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') },
  });
  expect(response.status()).toBe(201);
  await page.goto('/');
  await page.getByRole('button', { name: 'Switch to light theme', exact: true }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(245, 245, 247)');
  await expect(page.locator('body')).toHaveCSS('color', 'rgb(36, 36, 40)');
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect(page.getByRole('region', { name: 'Active database' }).getByRole('status')).toHaveText('Connected');
  mkdirSync('../.tools/theme-screenshots', { recursive: true });
  await page.screenshot({ path: '../.tools/theme-screenshots/dashboard-light.png', fullPage: true });

  await page.getByRole('link', { name: 'SQL Workspace', exact: true }).click();
  await expect(page.locator('.monaco-editor')).toBeVisible();
  await expect(page.locator('.monaco-editor').first()).toHaveCSS('background-color', 'rgb(255, 255, 255)');
  await page.getByRole('button', { name: 'Use plain text editor', exact: true }).click();
  await page.getByRole('textbox', { name: 'SQL editor', exact: true }).fill('SELECT id, name FROM customers');
  await page.getByRole('button', { name: 'Switch to dark theme', exact: true }).click();
  await expect(page.getByRole('textbox', { name: 'SQL editor', exact: true })).toHaveValue('SELECT id, name FROM customers');
  await page.getByRole('button', { name: 'Switch to light theme', exact: true }).click();
  await page.getByRole('button', { name: 'Use code editor', exact: true }).click();
  await expect(page.locator('.monaco-editor').first()).toHaveCSS('background-color', 'rgb(255, 255, 255)');
  await page.screenshot({ path: '../.tools/theme-screenshots/editor-light.png', fullPage: true });

  for (const [link, heading] of [['Database Map', 'Database map'], ['Table Designer', 'Visual table designer'], ['Practice Mode', 'SQL Practice'], ['Study Notes', 'Study Notes'], ['Query History', 'Query history'], ['Settings', 'Workspace settings']]) {
    if (link === 'Query History') await page.goto('/history');
    else if (link === 'Settings') await page.getByRole('button', { name: 'Account settings', exact: true }).click();
    else await page.getByRole('link', { name: link, exact: true }).click();
    await expect(page.getByRole('heading', { name: heading, exact: true })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
    if (link === 'Database Map') {
      await expect(page.getByRole('heading', { name: 'Choose your database', exact: true })).toBeVisible();
      await expect(page.locator('.schema-node')).toHaveCount(0);
    }
  }
  await expect(page.getByRole('heading', { name: 'Service connections' })).toHaveCount(0);
  await expect(page.getByText('HttpOnly session cookie with server-side revocation.')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Database connections', exact: true })).toBeVisible();
  await page.screenshot({ path: '../.tools/theme-screenshots/settings-light.png', fullPage: true });
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Welcome back' })).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  expect(errors).toEqual([]);
});

test('theme switch works by keyboard on mobile and synchronizes browser tabs', async ({ page, context }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/');
  const toggle = page.getByRole('button', { name: 'Switch to light theme', exact: true });
  await toggle.focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  const second = await context.newPage();
  await second.goto('/');
  await expect(second.getByRole('button', { name: 'Switch to dark theme', exact: true })).toBeVisible();
  await second.getByRole('button', { name: 'Switch to dark theme', exact: true }).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await page.reload();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(page.locator('body')).toHaveCSS('background-color', 'rgb(14, 14, 17)');
});
