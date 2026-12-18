import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';
import { createMapDatabase } from './map-helpers';

test.beforeEach(async ({ context }) => {
  const response = await context.request.post('/api/auth/register', {
    headers: { 'X-QueryMind-Request': '1' },
    data: { name: 'Workflow audit', email: `workflow-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') },
  });
  expect(response.status()).toBe(201);
});

test('query history shows loading and recovery, and an empty search can be cleared', async ({ page, context }) => {
  const created = await context.request.post('/api/queries/execute', { headers: { 'X-QueryMind-Request': '1' }, data: { sql: 'SELECT id,name FROM products ORDER BY id', approved: true } });
  expect(created.ok()).toBeTruthy();
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  let unavailable = true;
  await page.route('**/api/history', async route => {
    await gate;
    if (unavailable) await route.fulfill({ status: 503, json: { detail: 'Temporarily unavailable.' } });
    else await route.continue();
  });
  await page.goto('/history');
  await expect(page.getByRole('status').filter({ hasText: 'Loading query history' })).toBeVisible();
  release();
  await expect(page.getByRole('heading', { name: 'History unavailable', exact: true })).toBeVisible();
  unavailable = false;
  await page.getByRole('button', { name: 'Retry history', exact: true }).click();
  await expect(page.locator('.history-row')).toHaveCount(1);
  await page.getByRole('textbox', { name: 'Search query history' }).fill('no matching query here');
  await expect(page.getByRole('heading', { name: 'No matching queries', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'clear the search', exact: true }).click();
  await expect(page.locator('.history-row')).toHaveCount(1);
});

test('meaningful charts, CSV, copy, map tools and draft connection restoration', async ({ page, context }) => {
  await context.grantPermissions(['clipboard-read', 'clipboard-write']);
  await page.goto('/assistant');
  await page.getByRole('button', { name: 'Use plain text editor', exact: true }).click();
  await page.getByRole('textbox', { name: 'SQL editor', exact: true }).fill('SELECT category,AVG(price) AS average_price FROM products GROUP BY category ORDER BY category');
  await page.getByRole('button', { name: 'Review & run', exact: true }).click();
  await page.getByRole('button', { name: 'Approve & execute', exact: true }).click();
  await expect(page.getByText('Query completed using the read-only connection.')).toBeVisible();
  await page.getByRole('button', { name: 'Chart view', exact: true }).click();
  await expect(page.locator('.recharts-surface')).toBeVisible();
  await page.getByRole('button', { name: 'Table view', exact: true }).click();
  const downloadPromise = page.waitForEvent('download');
  await page.getByRole('button', { name: 'CSV', exact: true }).click();
  const stream = await (await downloadPromise).createReadStream();
  let csv = '';
  for await (const chunk of stream!) csv += chunk.toString();
  expect(csv).toContain('average_price');
  expect(csv).toContain('Office');
  await page.getByRole('button', { name: 'Copy', exact: true }).click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toContain('AVG');
  const mapDatabase = await createMapDatabase(context.request, 'Map database', [
    'CREATE TABLE customers(id INTEGER PRIMARY KEY)', 'CREATE TABLE products(id INTEGER PRIMARY KEY)',
    'CREATE TABLE orders(id INTEGER PRIMARY KEY,customer_id INTEGER REFERENCES customers(id))',
    'CREATE TABLE order_items(id INTEGER PRIMARY KEY,product_id INTEGER REFERENCES products(id))',
  ]);
  await page.getByRole('button', { name: 'Highlight schema', exact: true }).click();
  await page.getByRole('combobox', { name: 'Map database' }).selectOption(mapDatabase.id);
  await expect(page.locator('.schema-node.highlighted')).toHaveCount(1);
  await page.getByLabel('Search tables').fill('PRODUCTS');
  await expect(page.locator('.schema-node')).toHaveCount(1);
  await page.getByLabel('Search tables').fill('');
  await page.getByRole('button', { name: 'Auto layout', exact: true }).click();
  await page.getByRole('button', { name: 'Refresh schema', exact: true }).click();
  await expect(page.locator('.schema-node')).toHaveCount(4);
  await page.locator('.schema-node').filter({ hasText: 'products' }).locator('header').click();
  await expect(page.getByRole('link', { name: 'Draft a change', exact: true })).toBeVisible();
  const headers = { 'X-QueryMind-Request': '1' };
  const database = await (await context.request.post('/api/connections', { headers, data: { name: 'Draft database' } })).json();
  const draft = await context.request.post('/api/designer/drafts', { headers, data: { database_id: database.id, table_name: 'audit_notes', columns: [{ name: 'id', type: 'INT', primary_key: true }, { name: 'content', type: 'TEXT' }] } });
  expect(draft.status()).toBe(201);
  await page.goto('/designer');
  await page.getByRole('button', { name: /audit_notes/ }).click();
  await expect(page.getByRole('combobox', { name: 'Active database' })).toHaveValue(database.id);
  await expect(page.getByRole('textbox', { name: 'Table name', exact: true })).toHaveValue('audit_notes');
  await expect(page.getByText('Draft loaded for its database. Generate a fresh preview against the current schema.')).toBeVisible();
  await page.goto('/settings');
  await page.getByRole('button', { name: 'Test connection', exact: true }).click();
  await expect(page.getByRole('status').filter({ hasText: 'Connected to Draft database' })).toBeVisible();
});

test('unsaved SQL explanation is visible and New clears its conversation state', async ({ page }) => {
  test.skip(process.env.E2E_LIVE_AI !== '1', 'Requires actual local inference.');
  test.setTimeout(180000);
  await page.goto('/assistant');
  await page.getByRole('button', { name: 'Use plain text editor', exact: true }).click();
  await page.getByRole('textbox', { name: 'SQL editor', exact: true }).fill('SELECT 1 AS connection_check');
  const responsePromise = page.waitForResponse(r => r.url().endsWith('/api/assistant/chat') && r.request().method() === 'POST', { timeout: 150000 });
  await page.getByRole('button', { name: 'Explain SQL', exact: true }).click();
  const response = await responsePromise;
  expect(response.status(), await response.text()).toBe(200);
  const data = await response.json();
  expect(data.kind).toBe('explanation');
  await expect(page.locator('.explanation')).toContainText(data.message);
  await page.getByRole('button', { name: 'Query helper', exact: true }).click();
  await page.getByRole('button', { name: 'New', exact: true }).click();
  await expect(page.locator('.explanation')).toHaveCount(0);
  await expect(page.getByRole('textbox', { name: 'SQL editor', exact: true })).toHaveValue(/SELECT 1;/);
});
