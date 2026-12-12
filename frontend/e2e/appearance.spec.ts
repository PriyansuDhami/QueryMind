import { test, expect } from '@playwright/test';
import { randomBytes } from 'node:crypto';

test('reduced-motion users retain theme switching and keyboard navigation without running animations', async ({ page, context }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const response = await context.request.post('/api/auth/register', { headers: { 'X-QueryMind-Request': '1' }, data: { name: 'Accessibility reviewer', email: `motion-${randomBytes(8).toString('hex')}@example.test`, password: randomBytes(18).toString('hex') } });
  expect(response.status()).toBe(201);
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Dashboard', exact: true })).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.getAnimations().filter(animation => animation.playState === 'running').length)).toBe(0);
  await page.getByRole('button', { name: 'Switch to light theme', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await page.getByRole('navigation', { name: 'Main navigation', exact: true }).getByRole('link', { name: 'Study Notes', exact: true }).focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', { name: 'What is a database?', exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.getAnimations().filter(animation => animation.playState === 'running').length)).toBe(0);
});
