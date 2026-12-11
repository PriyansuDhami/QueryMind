import { test, expect, type Page } from '@playwright/test';
import { randomBytes } from 'node:crypto';

async function register(page: Page) {
  const response = await page.request.post('/api/auth/register', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'Database learner', email: `study-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') } });
  expect(response.status()).toBe(201);
}

test('study chapters are searchable, linked, and navigable without changing database state', async ({ page }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await register(page);
  await page.goto('/');
  await page.getByRole('link', { name: 'Read database basics', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'What is a database?', exact: true })).toBeVisible();
  await expect(page.getByText('34 of 34 chapters', { exact: true })).toBeVisible();
  await page.getByRole('searchbox', { name: 'Search notes' }).fill('ACID');
  await page.getByRole('navigation', { name: 'Chapters', exact: true }).getByRole('link', { name: /Transactions and ACID/ }).click();
  await expect(page).toHaveURL(/topic=transactions/);
  await expect(page.getByRole('rowheader', { name: 'Atomicity', exact: true })).toBeVisible();
  await page.getByText('Show answer', { exact: true }).click();
  await expect(page.getByText(/The two related changes were split/)).toBeVisible();
  await page.reload();
  await expect(page.getByRole('heading', { name: 'Transactions and ACID properties', exact: true })).toBeVisible();
  await expect(page.locator('article details')).not.toHaveAttribute('open', '');
  await page.getByRole('button', { name: 'Next chapter', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Concurrency and isolation levels', exact: true })).toBeFocused();
  await page.goBack();
  await expect(page.getByRole('heading', { name: 'Transactions and ACID properties', exact: true })).toBeVisible();
  await page.getByRole('searchbox', { name: 'Search notes' }).fill('no-topic-987654');
  await expect(page.getByText('No matching chapters. Try a shorter term.')).toBeVisible();
  await page.getByRole('button', { name: 'Clear search', exact: true }).click();
  await page.getByRole('searchbox', { name: 'Search notes' }).fill('GraphQL');
  await page.getByRole('navigation', { name: 'Chapters', exact: true }).getByRole('link', { name: /GraphQL, REST, and SQL/ }).click();
  await expect(page.getByRole('heading', { name: 'GraphQL, REST, and SQL', exact: true })).toBeFocused();
  await expect(page.locator('article')).toContainText('do not add a GraphQL endpoint');
  await page.goto('/study?topic=window-functions');
  await expect(page.getByRole('heading', { name: 'Window functions: a worked guide', exact: true })).toBeVisible();
  await expect(page.locator('article')).toContainText('ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW');
  await page.getByRole('link', { name: 'Open SQL Practice', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'SQL Practice', exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});

test('study works on mobile with keyboard selection and contained code/table scrolling', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await register(page);
  await page.goto('/study?topic=window-functions');
  const picker = page.getByLabel('Choose a chapter');
  await expect(picker).toHaveValue('window-functions');
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await picker.focus();
  await page.keyboard.press('g');
  await page.keyboard.press('Escape');
  await picker.selectOption('graphql');
  await expect(page.getByRole('heading', { name: 'GraphQL, REST, and SQL', exact: true })).toBeFocused();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.getByRole('searchbox', { name: 'Search notes' }).fill('window');
  await picker.selectOption('window-functions');
  await expect(page.getByRole('heading', { name: 'Window functions: a worked guide', exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(page.getByRole('textbox', { name: /^My notes / })).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBeTruthy();
  await page.getByRole('button', { name: 'Hide notes', exact: true }).click();
  await page.screenshot({ path: '../.tools/study-mobile.png', fullPage: true });
});

test('optional notes save selected text, preserve chapter drafts, and stay account-scoped', async ({ page }) => {
  await register(page);
  await page.goto('/study?topic=transactions');
  const notes = page.getByRole('textbox', { name: /^My notes / });
  await expect(notes).not.toBeVisible();
  await expect(page.getByText('My doubts and questions')).toHaveCount(0);
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(notes).toBeEnabled();
  await page.locator('article header > p').last().evaluate(element => {
    const range = document.createRange(); range.selectNodeContents(element);
    const selection = window.getSelection(); selection?.removeAllRanges(); selection?.addRange(range);
    document.dispatchEvent(new Event('selectionchange'));
  });
  await page.getByRole('button', { name: 'Add selected text to notes', exact: true }).click();
  await expect(notes).toHaveValue(/all-or-nothing/);
  await page.getByRole('button', { name: 'Save notes', exact: true }).click();
  await expect(page.getByText('Notes saved to your account.', { exact: true })).toBeVisible();
  await page.reload();
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(notes).toHaveValue(/all-or-nothing/);
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Open notes', exact: true })).toBeFocused();
  await expect(notes).not.toBeVisible();
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await notes.fill('My unsaved revision');
  await page.getByRole('button', { name: 'Next chapter', exact: true }).click();
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(notes).toHaveValue('');
  await page.getByRole('button', { name: 'Previous chapter', exact: true }).click();
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(notes).toHaveValue('My unsaved revision');
  await page.getByRole('button', { name: 'Save notes', exact: true }).click();
  await expect(page.getByText('Notes saved to your account.', { exact: true })).toBeVisible();
  await page.screenshot({ path: '../.tools/study-desktop.png', fullPage: true });
  await page.request.post('/api/auth/logout', { headers: { 'X-QueryMind-Request': '1' } });
  await register(page);
  await page.goto('/study?topic=transactions');
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(notes).toBeEnabled();
  await expect(notes).toHaveValue('');
});

test('failed notes load can retry and a failed save keeps the draft', async ({ page }) => {
  await register(page);
  let failLoad = true; let failSave = true;
  await page.route('**/api/study/notes/database-basics', route => {
    if (route.request().method() === 'GET' && failLoad) return route.fulfill({ status: 503, json: { detail: 'Notes temporarily unavailable.' } });
    if (route.request().method() === 'POST' && failSave) return route.fulfill({ status: 503, json: { detail: 'Save temporarily unavailable.' } });
    return route.continue();
  });
  await page.goto('/study');
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  const notes = page.getByRole('textbox', { name: /^My notes / });
  await expect(page.locator('[data-study-notes]').getByRole('alert')).toContainText('Notes temporarily unavailable.');
  await expect(notes).toBeDisabled();
  failLoad = false;
  await page.getByRole('button', { name: 'Retry loading notes' }).click();
  await notes.fill('<script>This is plain study text</script>');
  await page.getByRole('button', { name: 'Save notes', exact: true }).click();
  await expect(page.locator('[data-study-notes]').getByRole('alert')).toContainText('Save temporarily unavailable.');
  await expect(notes).toHaveValue('<script>This is plain study text</script>');
  failSave = false;
  await page.getByRole('button', { name: 'Save notes', exact: true }).click();
  await expect(page.getByText('Notes saved to your account.', { exact: true })).toBeVisible();
  await page.reload();
  await page.getByRole('button', { name: 'Open notes', exact: true }).click();
  await expect(notes).toHaveValue('<script>This is plain study text</script>');
});
