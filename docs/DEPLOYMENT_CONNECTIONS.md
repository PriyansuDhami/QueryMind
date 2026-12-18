# QueryMind deployment connections

Verified 18 December 2026 (India time).

[Open QueryMind](https://querymind-preview.vercel.app) ·
[API health](https://querymind-api-fjjc.onrender.com/api/health/live) ·
[Verified CI run](https://github.com/PriyansuDhami/QueryMind/actions/runs/50243332981)

```mermaid
flowchart TD
    Developer[Developer] -->|Push source| GitHub[Private GitHub repository]
    GitHub --> Tests[GitHub Actions backend and browser tests]
    Tests -->|Build, deploy and verify| Vercel[Vercel frontend]
    GitHub -->|Backend changes: automatic Docker build| Render[Render Free API]
    Browser[User browser] -->|HTTPS| Vercel
    Vercel -->|Same-origin API proxy| Render
    Render --> Metadata[Neon application database]
    Render --> Workspaces[Neon personal workspace database]
    Render --> Redis[Render Free Key Value: rate limiting]
    Render --> MCP[Existing MCP subprocess]
    Render -.->|External hosting pending| Qdrant[Qdrant retrieval]
    Render -.->|External hosting pending| Ollama[Ollama models]
    Monitor[UptimeRobot: activation requested] -.->|Five-minute liveness check after activation| Render
```

## Verified deployment

| Component | Status |
| --- | --- |
| GitHub | Private `PriyansuDhami/QueryMind`; implementation pushed |
| CI | Backend, browser and Vercel deployment jobs passed |
| Vercel | Live frontend; production/preview API setting points to Render |
| Render | Free Docker web service, Singapore; public HTTPS liveness verified |
| Neon | Free QueryMind project; separate metadata and personal workspace databases |
| Personal workspaces | PostgreSQL schemas with separate reader/writer roles; isolation tested |
| Redis-compatible cache | Free Render Key Value, Singapore; private network access only |
| Persistence | Public API note, account and personal table survived a Render redeployment |
| Monitoring | Request submitted using the authorised account email; owner activation still required |
| AI services | Existing integrations retained; external Ollama/Qdrant hosting not configured |

The browser uses `/api/*` on Vercel. Vercel forwards those routes to the
server-only `API_INTERNAL_URL`. Database credentials and the encryption key are
stored outside Git and are never returned to the browser.

This is a fresh cloud installation. Existing PC accounts, notes and databases
were not migrated or deleted. New cloud personal tables live in Neon rather
than Render's temporary filesystem. The read-only synthetic Commerce sample
is rebuilt when needed; it contains no user data.

## Deployment automation

Pushing changes under `backend/**` triggers Render's Docker build automatically.
GitHub Actions separately runs backend/browser tests and deploys the frontend
after those tests pass. The frontend job verifies the configured API before
publication and checks the live proxy afterward. These are independent
deployment paths; a frontend CI pass does not certify a newer Render build or
the model services. Render keeps its previous deployment until a replacement
passes its health check.

## Verification performed

- 517 backend tests passed; 380 optional integration checks skipped. Expanded exercise parameterization increases both reference checks and optional native-database cases.
- Frontend type check and production build passed; 31 browser scenarios passed and two optional model scenarios were skipped. Backend, browser, and Vercel deployment jobs passed for the interface update.
- Migrations tested on an isolated Neon branch before the main installation.
- Live workspace tests covered CREATE, INSERT and SELECT, reader write denial,
  cross-workspace isolation, scoped schema mapping and saved notes.
- Public Render tests created a synthetic account, saved a note and a table,
  redeployed the container, then logged in and read the same data again.
- Vercel's deployed frontend and same-origin API health checks passed in CI.
- Live verification covered the six-item sidebar, absent Query History shortcuts, account settings on phones, all eight existing screen routes, finite motion, reduced-motion behavior, and no phone overflow.

Liveness checks do not query Neon or invoke models. UptimeRobot's request is
pending until the owner confirms the email. Free monitoring does not guarantee
continuous uptime: Render may restart or suspend services at its free limits.
Neon also has free storage/compute limits. No paid service was selected.

## Agent tooling

The existing Neon skills and account integrations were reused. The repository's
[Codex configuration](../.codex/config.toml) registers the official Neon MCP URL
with OAuth and contains no password. Global Codex configuration and existing
environment files were preserved. CLI authentication, connection credentials,
and the persistent cloud encryption key remain in ignored `.tools` files and
provider environment settings; never commit them.

See [Render configuration](RENDER_DEPLOYMENT.md) for settings and limitations.
