import test from 'node:test';
import assert from 'node:assert/strict';
import { verifyApi } from '../check_deployment_api.mjs';

test('accepts a real liveness response and uses the correct read-only endpoint', async () => {
  await verifyApi('https://api.example.test', { fetcher: async (url, options) => {
    assert.equal(url.pathname, '/api/health/live');
    assert.equal(options.redirect, 'error');
    return Response.json({ status: 'ok' });
  } });
});

test('retries a cold start and rejects an HTML landing page', async () => {
  let calls = 0;
  await verifyApi('https://api.example.test', { sleep: async () => {}, fetcher: async () => ++calls === 1 ? new Response('<html>Starting</html>') : Response.json({ status: 'ok' }) });
  assert.equal(calls, 2);
});

test('fails after bounded retries when the backend is unavailable', async () => {
  let calls = 0;
  await assert.rejects(verifyApi('https://api.example.test', { sleep: async () => {}, fetcher: async () => { calls++; throw new Error('offline'); } }), /Deployment blocked/);
  assert.equal(calls, 3);
});

test('rejects unsafe configuration before making any request', async () => {
  for (const origin of ['http://api.example.test', 'https://localhost', 'https://user:secret@api.example.test', 'https://api.example.test/path', 'https://api.example.test/?token=secret']) {
    await assert.rejects(verifyApi(origin, { fetcher: () => { assert.fail('Invalid configuration must not make requests'); } }));
  }
});
