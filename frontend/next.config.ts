import type { NextConfig } from 'next';
const apiOrigin = (process.env.API_INTERNAL_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');
if (process.env.VERCEL === '1') {
  const target = new URL(apiOrigin);
  if (!process.env.API_INTERNAL_URL || target.protocol !== 'https:' || ['localhost', '127.0.0.1', '[::1]'].includes(target.hostname)) {
    throw new Error('Set server-only API_INTERNAL_URL to your hosted HTTPS backend before deploying QueryMind to Vercel.');
  }
}
const config: NextConfig = {
  output: 'standalone',
  devIndicators: false,
  async rewrites() { return [{ source: '/api/:path*', destination: `${apiOrigin}/api/:path*` }]; },
};
export default config;
