import { expect, type APIRequestContext } from '@playwright/test';

export async function createMapDatabase(request: APIRequestContext, name: string, statements: string[]) {
  const headers = { 'X-QueryMind-Request': '1' };
  const created = await request.post('/api/connections', { headers, data: { name } });
  expect(created.status()).toBe(201);
  const database = await created.json();
  for (const sql of statements) {
    const preview = await request.post('/api/operations/preview', { headers, data: { database_id: database.id, sql } });
    expect(preview.status()).toBe(200);
    const proposal = await preview.json();
    const executed = await request.post('/api/operations/execute', { headers, data: { approval_token: proposal.approval_token, approved: true, confirmation: proposal.confirmation || '' } });
    expect(executed.status()).toBe(200);
  }
  return database;
}
