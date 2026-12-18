# Render deployment

QueryMind keeps its existing FastAPI backend in Docker and its Next.js frontend
on Vercel. A fresh cloud installation uses Neon PostgreSQL for account data,
notes, history, practice progress, and personal database workspaces.

```mermaid
flowchart LR
    GitHub -->|Docker build| Render[Render Free API]
    GitHub -->|CI tests and deployment| Vercel[Vercel frontend]
    Vercel -->|HTTPS API proxy| Render
    Render --> Metadata[Neon application database]
    Render --> Workspaces[Neon workspace database]
    Render --> Cache[Render Free Key Value: rate limits]
    Monitor[UptimeRobot: activation pending] -.->|Five-minute checks after activation| Render
```

## Storage and configuration

- `APP_DATABASE_URL`: direct application database, using `postgresql+psycopg://`
  and TLS. The existing driver supplies timeout startup options that Neon's
  pooled endpoint rejects; keep this connection direct.
- `MIGRATION_DATABASE_URL`: direct application connection for Alembic.
- `WORKSPACE_PROVIDER=postgres`: cloud-managed personal workspaces.
- `WORKSPACE_ADMIN_DATABASE_URL`: direct TLS connection to a separate database.
  This administrator must be able to create roles and schemas. Before enabling
  registrations, run `REVOKE CREATE ON SCHEMA public FROM PUBLIC;` in that database.
- `CONNECTION_ENCRYPTION_KEY`: one persistent Fernet key stored as a Render secret.
  Preserve this key: replacing it makes saved connection credentials unreadable.
- `REDIS_URL`: internal connection to the Key Value instance in the same region.
  Only short-lived rate-limit counters live here; no user data depends on it.
- `ENVIRONMENT=production`, `COOKIE_SECURE=true`, and exact `CORS_ORIGINS`.
- `BOOTSTRAP_SAMPLE_DATABASE=true`: rebuild only the shared synthetic read-only
  Commerce sample when absent. Personal data always lives in PostgreSQL.
- `PORT=10000`, `WEB_CONCURRENCY=1`: Docker runtime settings for Render Free.

Each personal workspace has its own schema and separate reader/writer roles.
The reader can select tables created by the writer; other workspaces are not
granted access. Stored connection URLs are encrypted in the application database
and never returned to the browser. Local installations continue using SQLite.

The existing Ollama and Qdrant integrations remain in the application. They
require reachable external services to support AI generation, embeddings and
document retrieval. Render Free cannot host the full local model stack. A live
API health check does not certify that AI dependencies are available.

## Deployment and verification

Deploy the private GitHub repository's `backend` directory as a Docker web
service on the **Free** plan, in the same region as Key Value. The image runs
Alembic migrations before Uvicorn. Store secret values in Render environment
settings, never in Git or a public workflow log.

Before changing Vercel's server-only `API_INTERNAL_URL`, verify the public API,
registration/login, a saved note and a personal table. Redeploy and verify those
same records again. Then set Vercel's API origin to the Render HTTPS URL and
rerun CI. Keep the existing deployment health gate enabled.

## Monitoring and limits

Create an external HTTP monitor targeting `/api/health/live`, with a five-minute
interval. Its owner must activate the email invitation. Do not use scheduled SQL
or model requests to keep services busy: these waste resources and prevent the
database from suspending. The liveness endpoint itself does not query Neon.

Render Free services can restart, sleep or be suspended when monthly allowances
are exhausted. Monitoring is not a guarantee of uninterrupted uptime. Files on
Render Free are temporary, and its free Key Value has no durable persistence.
Do not store accounts or personal SQLite files there. Neon also has free-plan
storage and compute limits; monitor usage before sharing broadly. Keep free
plans selected and do not add paid disks or upgrade services automatically.

Sources: [Render Free limits](https://render.com/docs/free),
[Key Value](https://render.com/docs/key-value),
[UptimeRobot agent monitoring](https://uptimerobot.com/ai-agent-monitoring/).
