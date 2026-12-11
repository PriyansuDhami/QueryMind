import { test, expect, type Page } from '@playwright/test';
import { randomBytes } from 'node:crypto';

async function register(page: Page) {
  const response = await page.request.post('/api/auth/register', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'First-year learner', email: `learner-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') } });
  expect(response.status()).toBe(201);
}
async function plainEditor(page: Page) {
  await expect(page.locator('.sql-editor .editor-label button')).toBeVisible();
  const toggle = page.getByRole('button', { name: 'Use plain text editor', exact: true });
  if (await toggle.isVisible()) await toggle.click();
  return page.getByRole('textbox', { name: 'SQL editor', exact: true });
}

test('beginner path explains SQL, compares samples, clears stale feedback and restores drafts', async ({ page }) => {
  await register(page);
  await page.goto('/');
  await page.getByRole('link', { name: 'Start learning SQL', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Meet your customers', exact: true })).toBeVisible();
  await page.getByText('SQL basics — help with your first query', { exact: true }).click();
  await expect(page.getByText('Choose the columns to show. Separate multiple columns with commas.')).toBeVisible();
  const editor = await plainEditor(page);
  await editor.fill('SELECT id FROM customers ORDER BY id');
  await page.getByRole('button', { name: 'Run query', exact: true }).click();
  await expect(page.getByText('Sample result differs', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Submit answer', exact: true }).click();
  await expect(page.locator('.verdict')).toContainText('Wrong Answer');
  const correct = 'SELECT id,name FROM customers ORDER BY id';
  await editor.fill(correct);
  await expect(page.locator('.verdict')).toHaveCount(0);
  await expect(page.locator('.sample-feedback')).toHaveCount(0);
  await page.getByRole('button', { name: 'Run query', exact: true }).click();
  await expect(page.getByText('Sample result matches', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Submit answer', exact: true }).click();
  await expect(page.getByText('4 / 4 datasets passed')).toBeVisible();
  await page.getByRole('button', { name: 'Next unsolved question', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'The product catalog', exact: true })).toBeVisible();
  const draft = 'SELECT name,price FROM products ORDER BY id';
  await editor.fill(draft);
  await page.getByRole('button', { name: 'Previous', exact: true }).click();
  await expect(editor).toHaveValue(correct);
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(editor).toHaveValue(draft);
  await page.reload();
  await expect(page.getByRole('heading', { name: 'The product catalog', exact: true })).toBeVisible();
  await expect(editor).toHaveValue(draft);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
});

test('practice drafts do not appear in another signed-in account', async ({ page }) => {
  await register(page);
  await page.goto('/practice?start=1');
  const editor = await plainEditor(page);
  const draft = '-- My draft\nSELECT email FROM customers';
  await editor.fill(draft);
  await page.request.post('/api/auth/logout', { headers: { 'X-QueryMind-Request': '1' } });
  await register(page);
  await page.goto('/practice?start=1');
  await expect(editor).not.toHaveValue(draft);
  await expect(editor).toHaveValue('-- Write your query here\nSELECT ');
});

test('failed question load can retry the actual endpoint', async ({ page }) => {
  await register(page);
  let failed = true;
  await page.route('**/api/practice/1', route => failed ? route.fulfill({ status: 503, json: { detail: 'Temporarily unavailable.' } }) : route.continue());
  await page.goto('/practice?start=1');
  await expect(page.getByRole('alert').filter({ hasText: 'Temporarily unavailable.' })).toBeVisible();
  failed = false;
  await page.getByRole('button', { name: 'Retry question', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Meet your customers', exact: true })).toBeVisible();
});

test('a late question response cannot replace the question currently open', async ({ page }) => {
  await register(page);
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/practice/1', async route => { await gate; await route.continue(); });
  try {
    await page.goto('/practice?start=1');
    await expect(page.getByText('Loading challenge…', { exact: true })).toBeVisible();
    await page.getByRole('button', { name: 'Next', exact: true }).click();
    await expect(page.getByRole('heading', { name: 'The product catalog', exact: true })).toBeVisible();
    const oldResponse = page.waitForResponse(r => r.url().endsWith('/api/practice/1'));
    release();
    await oldResponse;
    await expect(page.getByRole('heading', { name: 'The product catalog', exact: true })).toBeVisible();
    await expect(page.getByRole('heading', { name: 'Meet your customers', exact: true })).not.toBeVisible();
  } finally { release(); }
});
