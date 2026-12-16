import { pathToFileURL } from 'node:url';

export async function verifyApi(origin, { fetcher = fetch, sleep = ms => new Promise(resolve => setTimeout(resolve, ms)), attempts = 3 } = {}) {
  const url = new URL(origin);
  if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash || url.pathname !== '/' || url.port) {
    throw new Error('API_INTERNAL_URL must be a public HTTPS origin without credentials, path, query, or port.');
  }
  if (['localhost', '127.0.0.1', '[::1]'].includes(url.hostname)) throw new Error('The deployed API must be publicly reachable.');
  for (let attempt = 1; attempt <= attempts; attempt++) {
    try {
      const response = await fetcher(new URL('/api/health/live', url), { signal: AbortSignal.timeout(10000), redirect: 'error' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const body = await response.json();
      if (body?.status !== 'ok') throw new Error('Unexpected API health response');
      return;
    } catch {
      console.error(`Backend health attempt ${attempt}/${attempts} failed for ${url.hostname}.`);
      if (attempt < attempts) await sleep(3000);
    }
  }
  throw new Error('Deployment blocked: the configured backend is unavailable. Restore its persistent services and HTTPS URL, update Vercel API_INTERNAL_URL if it changed, then rerun this workflow. An expired temporary tunnel cannot be repaired by rebuilding the frontend.');
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  try {
    if (!process.env.API_INTERNAL_URL) throw new Error('Set the production API_INTERNAL_URL in Vercel.');
    await verifyApi(process.env.API_INTERNAL_URL);
    console.log('Backend API health verified.');
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
