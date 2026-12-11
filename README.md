# QueryMind

A database development workspace with a dark responsive interface, local Llama conversations, live schema inspection, reviewed SQL reads/writes, private connections, visual migration drafts, 60 core practice challenges and scheduled daily questions.

See the [database assistant upgrade](docs/ASSISTANT.md) for operation support, connection provisioning, security boundaries, tested dialects and reproducible commands.

Daily questions and the latest workflow checks are documented in [daily practice](docs/DAILY_PRACTICE.md), [the feature audit](docs/FEATURE_AUDIT.md), and [beginner usability improvements](docs/BEGINNER_USABILITY.md).

![QueryMind dashboard](docs/screenshots/dashboard-desktop.png)

## What is implemented

- Seven functional modules: dashboard, assistant, database map, table designer, practice, history and settings.
- FastAPI authentication with Argon2 passwords, hashed opaque sessions, HttpOnly cookies, same-origin mutation checks, rate limits and audit records.
- Live allowlisted SQLAlchemy metadata, actual FK edges, XYFlow pan/zoom/search/layout and selectable table details.
- LangGraph workflow: MCP schema inspection → scoped Qdrant examples → Ollama generation → SQLGlot qualification/validation → up to three attempts. Generation never executes SQL. Offline AI returns a clear error; no synthetic model response substitutes for inference.
- A separate review/approval dialog for validated reads and writes, typed destructive confirmations, single-use schema-bound approvals, row/time limits, result table, CSV download and optional Recharts visualization.
- Owned SQLite workspaces and administrator-provisioned MySQL/PostgreSQL connections with independent permissions; persisted multi-turn conversations and live tables/views/constraints/indexes.
- Explicitly requested explanation and schema highlighting. Only successfully executed, explicitly verified owned queries enter retrieval. Schema fingerprints invalidate stale examples.
- Deterministic create/add-column/rename migration previews, PK/FK/nullable/unique settings and private saved drafts.
- 20 easy, 25 medium, 15 hard exercises with schemas, sample rows, reviewed sample outputs, reference solutions, hints and three additional hidden datasets each.
- One new daily SQL exercise at midnight India time, a persistent archive and progress, with 30 additional original problems initially queued. The queue can be extended by an administrator; it does not depend on inference.
- Semantic grading with duplicate, NULL, numeric and requested-order handling. Disposable subprocesses run independent in-memory SQLite databases, AST checks, authorizer restrictions, VM step limits, parent deadlines, and Linux CPU/address-space limits. Reference/sample parity is pinned in tests.
- Alembic application migrations, six-service Docker Compose infrastructure plus a model download job, health checks, persistent volumes and GitHub Actions.

The original **shared Commerce workspace** remains SELECT-only and accessible to all installation members. New personal workspaces and external connections are owner-scoped; history, conversations, drafts, progress and retrieval remain isolated. External credentials are provisioned through the administrator CLI, not arbitrary browser URLs. Organization membership management is not implemented. Disable open registration before connecting private organizational data to the shared connection.

## Verification status

Local backend tests, real MCP stdio transport, embedded Qdrant isolation, migration round trip, frontend TypeScript/production build, and Chromium desktop/mobile journeys were run. See [verification report](docs/VERIFICATION.md).

Actual SQLite, MySQL 8.4, PostgreSQL 17, MCP, Ollama inference/embeddings and networked Qdrant were exercised locally. See the [verification report](docs/VERIFICATION.md) for exact checks and remaining gates. SQL Server is experimental and unverified. The full production Compose topology and production Redis/HTTPS remain deployment gates. This repository has not been published or deployed.

Reviewed DDL/DML are available through SQL Workspace for authorized private connections. The designer remains a draft tool. AI-generated exercises, custom-schema practice generation, organization membership management, SSO, password recovery and account lifecycle administration remain deferred. Commerce remains read-only.

## Layout

```text
QueryMind/
  frontend/
    app/                 Next.js routes and responsive design system
    components/modules/  Separate dashboard, assistant, designer, practice, history, settings
    components/          Shell, live XYFlow map, Monaco, Recharts, shadcn-style Button
    lib/                 Typed API client and shared utilities
    e2e/                 Real browser journeys
    scripts/             Copy Monaco assets locally, without a CDN dependency
  backend/
    app/                 Auth, models, schema, SQL boundary, AI/RAG/MCP, designer, practice
    migrations/          Alembic application schema
    tests/               Security, contracts, grading and integration tests
  infra/mysql/           Synthetic seed data and separate database grants
  scripts/               Secret generation and local service launcher
  docs/                  Architecture/API contracts, verification and screenshots
  .github/workflows/     Backend, build and browser CI
  docker-compose.yml
```

Read [the architecture and API contracts](docs/ARCHITECTURE.md) and [exported OpenAPI request schemas](docs/openapi.json). Interactive backend OpenAPI is available at `http://localhost:8000/docs` while running.

## Quick start: Docker

Install Docker with Compose v2 and allocate enough memory/disk for MySQL, Qdrant, the Node build and local models. CPU inference works; a persistent GPU host can improve model latency. Model downloads require outbound network access.

From the repository root:

```sh
python scripts/configure.py
docker compose up --build -d
docker compose logs -f model-init backend
```

The model-init job pulls `llama3.2:3b` and `nomic-embed-text` before FastAPI starts. Open [QueryMind](http://localhost:3000) and create a local account. Example question: “Show the top 5 customers who placed the most orders.” Review the SQL before approving execution. The seeded dataset uses fictional names and `.test` email addresses.

The generated root `.env` contains random independent secrets and is ignored by Git. `.env.example` documents the values. Re-running the configurator refuses to overwrite secrets. MySQL initialization runs only for a fresh MySQL volume; changing `.env` does not rotate existing accounts. Plan credential rotation explicitly.

```sh
docker compose ps
docker compose down
```

`down` preserves named data volumes. Compose exposes only the frontend and API on loopback. Ollama, Qdrant, MySQL and Redis have no host ports. Do not expose their unauthenticated local-development endpoints to the public internet.

## Local development without Docker

Requirements: Python 3.12+, Node 24 and npm. This mode creates actual SQLite application and commerce files under `backend/data/`. It supports authentication, schema maps, manual read-only SQL, designer drafts and all practice features. AI generation/verification requires real Ollama and Qdrant; it deliberately has no mock fallback.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend
npm ci
cd ..
python scripts\dev.py
```

On Linux/macOS use `.venv/bin/python -m pip install -r backend/requirements.txt`. `python scripts/dev.py` starts both installed services; Ctrl+C stops its children. The Windows runtime used during development lacked npm on PATH; its task-local CLI can be invoked as `node .tools/package/bin/npm-cli.js` if still present. A normal Node installation includes npm.

To add local AI, run Ollama and Qdrant privately, then pull the configured models:

```sh
ollama pull llama3.2:3b
ollama pull nomic-embed-text
docker run --rm -p 127.0.0.1:6333:6333 qdrant/qdrant:v1.20.2
```

The default URLs are `http://localhost:11434` and `http://localhost:6333`. Override server settings in `backend/.env`; never use a `NEXT_PUBLIC_` variable for these URLs or database credentials. Settings are read when the backend starts. Settings → Service connections checks the process and configured model presence.

The SQLite practice sandbox accepts MySQL syntax and transpiles approved queries with SQLGlot. Engine-specific MySQL functions outside the allowlist or unsupported by SQLite produce explicit errors. String comparisons use SQLite semantics in practice. The connected Docker workspace uses MySQL 8.4; all 60 references also have an opt-in MySQL parity test.

## Tests

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest tests -q
cd ..\frontend
npm run typecheck
npm run build
npx playwright install chromium
npm run test:e2e
```

Start both servers before E2E tests. The browser suite registers synthetic QA accounts and performs actual API calls against the seed workspace. Tests use doubles only for deterministic unit coverage of AI retries; they are not application features. Golden sample outputs are separate from reference execution. Three hidden variants cover ties, duplicate names, NULLs, zero values, missing relationships and empty order tables. A grading subprocess never receives database or model credentials.

For live MySQL gates after Compose is running, execute tests inside the backend container using its private read-only DSN:

```sh
docker compose --profile test run --rm mysql-tests
```

The test service mounts the source tests read-only. Its 61 checks require the original synthetic commerce seed, not a private or modified database.

For a real model/service smoke test (generation → explicit approved execution → verification → scoped retrieval), run:

```sh
docker compose exec backend python -m app.smoke
```

That smoke command creates a disposable synthetic account, executes a read-only seed query and saves a verified example. It requires registration to be enabled and fails if any real service cannot complete its part. Do not run it against a production database.

## Configuration and deployment

For Vercel, import this repository, select `frontend` as the root directory, use Node 24 and the standard Next.js preset, and set **server-only** `API_INTERNAL_URL=https://your-api.example`. Rewrites are compiled at build time: rebuild after changing this URL. The browser continues calling `/api` on the frontend origin, so session cookies remain same-origin.

Build the FastAPI image from `backend/Dockerfile` and deploy it on persistent container hosting. Run Alembic once as a release step before scaling workers; the bundled startup command is convenient for a single development replica. Use hosted/persistent MySQL, Qdrant and Redis. Run Ollama on a separate persistent server with the required models and private connectivity. Vercel does not run the persistent inference stack.

Production backend settings:

| Variable | Purpose |
|---|---|
| `ENVIRONMENT=production` | Requires a managed application DB, secure cookies, Redis and vault key |
| `COOKIE_SECURE=true` | HTTPS-only session cookie |
| `REGISTRATION_ENABLED=false` | Require administrator provisioning for private workspaces |
| `APP_DATABASE_URL` | Application database credentials, separate from reader |
| `QUERY_DATABASE_URL` | SELECT-only commerce/workspace account; configure TLS with provider CA |
| `ALLOWED_TABLES` | Comma-separated authorized tables |
| `DATABASE_ID`, `DATABASE_NAME` | Stable retrieval namespace and display label |
| `CORS_ORIGINS` | Exact HTTPS frontend origin, comma-separated for multiple origins |
| `REDIS_URL` | Private/TLS rate-limiter URL |
| `QDRANT_URL`, `QDRANT_API_KEY` | Private or HTTPS authenticated vector service |
| `OLLAMA_URL`, `OLLAMA_API_KEY` | Private Ollama gateway and optional bearer authentication |
| `OLLAMA_MODEL`, `EMBEDDING_MODEL` | Installed generation and embedding model names |
| `QUERY_TIMEOUT_MS`, `ROW_LIMIT` | Default 3,000 ms / 500 rows |
| `CONNECTION_ENCRYPTION_KEY` | Persistent Fernet key for owned connection credentials |
| `WORKSPACE_DIRECTORY` | Persistent root for owned SQLite files |
| `APPROVAL_SECONDS`, `MAX_AFFECTED_ROWS` | Defaults 300 seconds / 1,000 mutated rows |

Store secrets in the hosting platform’s secret manager. Keep app/query database accounts separate. The shared Commerce reader has no DDL privileges. Provision a separate, schema-scoped writer only for private connections that need approved mutations. Disable public access to data/AI services, terminate HTTPS at a trusted gateway, set request-body/concurrency limits there, and run the live MySQL and model smoke gates before connecting non-synthetic data. The default Uvicorn command ignores proxy headers; configure trusted proxy addresses explicitly if enabling them. A shared reverse proxy without trusted client-IP forwarding produces a shared rate-limit bucket; configure this before scaling. Keep tracing disabled unless your organization explicitly approves sending prompts/schema to a tracing provider.

Provision an installation member after running migrations:

```sh
python -m app.manage create-user member@example.com
```

Passwords are collected with `getpass`; do not pass them as command-line arguments. Every member can access the configured shared Commerce workspace. Private connections are owner-scoped; organization membership and connection sharing remain unavailable. See [connection provisioning](docs/ASSISTANT.md).

`/api/health/live` is an unauthenticated process probe; `/api/health/ready` is an authenticated dependency/model diagnostic. Production monitoring should use an internal authenticated readiness check. Preserve persistent volumes, plan backups and rotate credentials independently of image updates.

Initialize and push to your own GitHub repository when ready:

```sh
git init
git add .
git commit -m "Build QueryMind SQL workspace"
git remote add origin <your-private-repository-url>
git push -u origin main
```

The included CI workflow runs backend tests, Compose configuration checks, TypeScript/build and Chromium journeys. It does not download a model or certify external services. [Ollama embedding API](https://docs.ollama.com/api/embed), [Qdrant filtering](https://qdrant.tech/documentation/search/filtering/), [SQLGlot qualification](https://github.com/tobymao/sqlglot/blob/main/sqlglot/optimizer/qualify.py), and the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) document the service interfaces used here.
