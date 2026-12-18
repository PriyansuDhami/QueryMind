import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';
import { mkdirSync } from 'node:fs';

test.beforeEach(async ({ context }) => {
  const response = await context.request.post('/api/auth/register', {
    headers: { 'X-QueryMind-Request': '1' },
    data: { name: 'Morgan Lee', email: `dashboard-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') },
  });
  expect(response.status()).toBe(201);
});

test('temporary session errors show a retry instead of a sign-in form', async ({ page }) => {
  let unavailable = true;
  await page.route('**/api/auth/me', route => unavailable
    ? route.fulfill({ status: 429, json: { detail: 'Too many requests. Please try again in a minute.' } })
    : route.continue());
  await page.goto('/');
  await expect(page.getByRole('alert').filter({ hasText: 'Too many requests' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Welcome back' })).not.toBeVisible();
  unavailable = false;
  await page.getByRole('button', { name: 'Retry session check' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
});

test('restricted browser storage does not block opening or switching databases', async ({ page, context }) => {
  const created = await context.request.post('/api/connections', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'Restricted-storage database' } });
  expect(created.status()).toBe(201);
  const database = await created.json();
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => {
    for (const storage of ['localStorage', 'sessionStorage']) Object.defineProperty(window, storage, { get() { throw new DOMException('Storage access blocked', 'SecurityError'); } });
  });
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await page.getByRole('combobox', { name: 'Active database' }).selectOption(database.id);
  await page.getByRole('navigation', { name: 'Main navigation' }).getByRole('link', { name: 'SQL Workspace', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'SQL Workspace', exact: true })).toBeVisible();
  await expect(page.getByRole('combobox', { name: 'Active database' })).toHaveValue(database.id);
  expect(errors).toEqual([]);
});

test('malformed optional highlights cannot crash a returning visit', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.addInitScript(() => sessionStorage.setItem('qm-highlight', '{invalid-json'));
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test('a non-JSON startup response shows recovery and a retry opens the account', async ({ page }) => {
  let unavailable = true;
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/api/auth/me', route => unavailable ? route.fulfill({ status: 200, contentType: 'text/html', body: '<html>Starting service</html>' }) : route.continue());
  await page.goto('/');
  await expect(page.getByRole('alert').filter({ hasText: 'unexpected response' })).toBeVisible();
  unavailable = false;
  await page.getByRole('button', { name: 'Retry session check' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test('an unavailable connection list can recover without reloading or signing in again', async ({ page }) => {
  let unavailable = true;
  await page.route('**/api/connections', route => unavailable ? route.fulfill({ status: 503, json: { detail: 'Temporarily unavailable.' } }) : route.continue());
  await page.goto('/');
  await expect(page.getByRole('alert').filter({ hasText: 'Database connections could not be loaded.' })).toBeVisible();
  unavailable = false;
  await page.getByRole('button', { name: 'Retry connections' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
});

test('loading waits for actual dashboard data without displaying empty or zero activity', async ({ page }) => {
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/dashboard', async route => { await gate; await route.continue(); });
  try {
    await page.goto('/');
    await expect(page.getByText('Loading recent queries…')).toBeVisible();
    await expect(page.getByText('Loading progress…')).toBeVisible();
    await expect(page.getByRole('heading', { name: 'No recent queries' })).not.toBeVisible();
    await expect(page.getByRole('region', { name: 'Database statistics' })).not.toContainText('0 /');
  } finally { release(); }
  await expect(page.getByRole('heading', { name: 'No recent queries' })).toBeVisible();
  await expect(page.getByRole('region', { name: 'Database statistics' })).toContainText('0 /');
});

test('failed dashboard request shows unavailable metrics and can retry the real endpoint', async ({ page }) => {
  let failed = true;
  await page.route('**/api/dashboard', route => failed
    ? route.fulfill({ status: 503, json: { detail: 'Service temporarily unavailable.' } })
    : route.continue());
  await page.goto('/');
  await expect(page.getByRole('main').getByRole('alert')).toContainText('Unable to load dashboard data.');
  await expect(page.getByText('Recent queries could not be loaded.')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'No recent queries' })).not.toBeVisible();
  await expect(page.getByRole('region', { name: 'Database statistics' })).not.toContainText('0 /');
  failed = false;
  await page.getByRole('button', { name: 'Retry', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'No recent queries' })).toBeVisible();
  await expect(page.getByRole('main').getByRole('alert')).not.toBeVisible();
});

test('disconnected database is explicit and does not imply there are zero tables', async ({ page }) => {
  await page.route('**/api/dashboard', async route => {
    const response = await route.fetch();
    const actual = await response.json();
    await route.fulfill({ response, json: { ...actual, connection: { ...actual.connection, connected: false, tables: 0, dialect: 'unknown' } } });
  });
  await page.goto('/');
  const connection = page.getByRole('region', { name: 'Active database' });
  await expect(connection.getByRole('status')).toHaveText('Disconnected');
  await expect(connection).toContainText('The database could not be reached.');
  const tables = page.getByRole('heading', { name: 'Tables', exact: true }).locator('..');
  await expect(tables).toContainText('—');
  await expect(page.getByRole('link', { name: 'SQL Practice', exact: false }).first()).toHaveAttribute('href', '/practice');
});

test('populated dashboard reflects real queries and practice progress on desktop and mobile', async ({ page, context }) => {
  const headers = { 'X-QueryMind-Request': '1' };
  const queryResponse = await context.request.post('/api/queries/execute', { headers, data: { sql: 'SELECT id,name FROM customers ORDER BY id', approved: true } });
  expect(queryResponse.ok()).toBeTruthy();
  const query = await queryResponse.json();
  const practice = await context.request.post('/api/practice/1/submit', { headers, data: { sql: 'SELECT id,name FROM customers ORDER BY id' } });
  expect((await practice.json()).status).toBe('Accepted');
  const data = await (await context.request.get('/api/dashboard')).json();
  await page.goto('/');
  await expect(page.locator('.profile')).toContainText('Morgan Lee');
  await expect(page.getByText('Signed in as')).toHaveCount(0);
  await expect(page.getByRole('link', { name: 'View history', exact: true })).toHaveCount(0);
  const statistics = page.getByRole('region', { name: 'Database statistics' });
  await expect(statistics.getByRole('heading', { name: 'Queries', exact: true }).locator('..')).toContainText(String(data.queries));
  await expect(statistics.getByRole('heading', { name: 'Tables', exact: true }).locator('..')).toContainText(String(data.connection.tables));
  await expect(page.getByRole('progressbar', { name: 'Practice challenges solved' })).toHaveAttribute('value', String(data.solved));
  await expect(statistics).toContainText(`${data.solved} / ${data.question_count}`);
  await expect(page.getByRole('link', { name: 'Open query: SQL workspace query', exact: true })).toHaveAttribute('href', `/assistant?query=${query.query_id}`);
  for (const [name, href] of [['SQL Workspace', '/assistant'], ['Schema Explorer', '/map'], ['Table Designer', '/designer'], ['SQL Practice', '/practice']]) {
    const workspace = page.getByRole('region', { name: 'Tools', exact: true });
    await expect(workspace.getByRole('link', { name: new RegExp(`^${name}`) })).toHaveAttribute('href', href);
  }
  mkdirSync('../docs/screenshots', { recursive: true });
  await page.screenshot({ path: '../docs/screenshots/dashboard-overview-desktop.png', fullPage: true });
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  await page.screenshot({ path: '../docs/screenshots/dashboard-overview-mobile.png', fullPage: true });
  await page.getByRole('link', { name: 'SQL workspace query', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(page).toHaveURL(new RegExp(`/assistant\\?query=${query.query_id}$`));
  await expect(page.getByRole('heading', { name: 'SQL Workspace', exact: true })).toBeVisible();
});
