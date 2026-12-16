import { test, expect, type Page } from '@playwright/test';
import { randomBytes } from 'node:crypto';
import { mkdirSync } from 'node:fs';

async function register(page: Page) {
  const response = await page.context().request.post('/api/auth/register', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'Database developer', email: `assistant-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(20).toString('hex') } });
  expect(response.status()).toBe(201);
  await page.goto('/settings');
  await expect(page.getByRole('heading', { name: 'Database connections', exact: true })).toBeVisible();
}

async function workspace(page: Page, name: string) {
  await page.getByLabel('New database workspace').fill(name);
  await page.getByRole('button', { name: 'Create workspace', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: `Created ${name}` })).toBeVisible();
  await page.getByRole('combobox', { name: 'Active database' }).selectOption({ label: `${name} · sqlite` });
}

async function edit(page: Page, sql: string) {
  await expect(page.locator('.sql-editor .editor-label button')).toBeVisible();
  const toggle = page.getByRole('button', { name: 'Use plain text editor', exact: true });
  if (await toggle.isVisible()) await toggle.click();
  await page.getByRole('textbox', { name: 'SQL editor', exact: true }).fill(sql);
}

async function approve(page: Page, confirmation = '') {
  await page.getByRole('button', { name: 'Review & run', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  const execute = dialog.getByRole('button', { name: 'Approve & execute', exact: true });
  if (confirmation) {
    await expect(execute).toBeDisabled();
    await dialog.getByRole('textbox', { name: 'Destructive operation confirmation' }).fill('yes');
    await expect(execute).toBeDisabled();
    await dialog.getByRole('textbox', { name: 'Destructive operation confirmation' }).fill(confirmation);
  }
  await execute.click();
  await expect(dialog).not.toBeVisible();
  await expect(page.getByRole('status').filter({ hasText: /completed/ }).first()).toBeVisible();
}

test('connection switching, approval, writes, schema refresh and permission revocation', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', error => errors.push(error.message));
  await register(page);
  await workspace(page, 'University UI');
  await page.goto('/assistant');
  await page.getByRole('button', { name: 'SQL editor', exact: true }).click();
  await edit(page, 'CREATE TABLE students(id INTEGER PRIMARY KEY,name TEXT,class TEXT)');
  await approve(page);
  await expect(page.locator('aside summary').filter({ hasText: 'main.students' })).toBeVisible();
  await edit(page, 'ALTER TABLE students ADD COLUMN email TEXT');
  await approve(page, 'ALTER students');
  await edit(page, "INSERT INTO students(id,name,class,email) VALUES(1,'Asha','10','asha@example.test')");
  await approve(page);
  await edit(page, "SELECT name,email FROM students WHERE class='10'");
  await approve(page);
  await expect(page.getByRole('cell', { name: 'Asha', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Database explorer', exact: true }).click();
  await expect(page.getByText('email', { exact: true })).toBeVisible();
  await page.goto('/settings');
  await workspace(page, 'HR UI');
  await page.goto('/assistant');
  await page.getByRole('button', { name: 'SQL editor', exact: true }).click();
  await edit(page, 'SELECT * FROM students');
  await page.getByRole('button', { name: 'Review & run', exact: true }).click();
  await expect(page.getByRole('main').getByRole('alert')).toContainText('does not exist');
  await expect(page.getByRole('dialog')).not.toBeVisible();
  await page.getByRole('combobox', { name: 'Active database' }).selectOption({ label: 'University UI · sqlite' });
  await edit(page, 'DROP TABLE students');
  await approve(page, 'DROP students');
  await expect(page.locator('aside summary').filter({ hasText: 'main.students' })).not.toBeVisible();
  await page.goto('/settings');
  await page.getByText('Database permissions', { exact: true }).click();
  await page.getByLabel('DROP', { exact: true }).uncheck();
  await page.getByRole('button', { name: 'Save permissions', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Connection permissions saved.' })).toBeVisible();
  await page.goto('/assistant');
  await page.getByRole('button', { name: 'SQL editor', exact: true }).click();
  await edit(page, 'DROP TABLE any_table');
  await page.getByRole('button', { name: 'Review & run', exact: true }).click();
  await expect(page.getByRole('main').getByRole('alert')).toContainText('not permitted');
  expect(errors).toEqual([]);
});

test('real conversational model creates a table only after UI approval', async ({ page }) => {
  test.skip(process.env.E2E_LIVE_AI !== '1', 'Requires actual Ollama and Qdrant services; no AI mock fallback.');
  test.setTimeout(240000);
  await register(page);
  await workspace(page, 'Live AI University');
  await page.goto('/assistant');
  await page.getByRole('button', { name: 'Query helper', exact: true }).click();
  await page.getByRole('textbox', { name: 'Database question' }).fill('Create a students table with id INTEGER PRIMARY KEY and student_name TEXT.');
  const response = page.waitForResponse(r => r.url().endsWith('/api/assistant/chat') && r.request().method() === 'POST', { timeout: 180000 });
  await page.getByRole('button', { name: 'Send instruction', exact: true }).click();
  const result = await response;
  expect(result.status(), await result.text()).toBe(200);
  expect((await result.json()).preview.operation).toBe('CREATE');
  await expect(page.locator('aside summary').filter({ hasText: 'main.students' })).not.toBeVisible();
  await approve(page);
  await expect(page.locator('aside summary').filter({ hasText: 'main.students' })).toBeVisible();
  mkdirSync('../docs/screenshots', { recursive: true });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({ path: '../docs/screenshots/assistant-conversation.png', fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.screenshot({ path: '../docs/screenshots/assistant-conversation-mobile.png', fullPage: true });
});
