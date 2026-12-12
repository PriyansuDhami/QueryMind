# Setup and deployment

See [Docker Ollama](DOCKER_OLLAMA.md) for the local model configuration.

## Windows first-run setup

Download or clone the complete project, extract it to a writable folder, and double-click `Start QueryMind.cmd`. The launcher checks Docker Desktop and installs it using WinGet if missing. It then starts Linux containers, generates random local credentials without overwriting an existing `.env`, builds the app, runs migrations, initializes the sample database, downloads the SQL and embedding models, and verifies readiness before opening http://localhost:3000. Python, Node, MySQL, Redis, Qdrant, and Ollama run inside Docker; separate host installations are unnecessary.

Internet access is needed for the initial installation, images, packages, and model downloads. Windows may require administrator approval, virtualization/WSL setup, Docker's first-run prompts, or a restart. The launcher reports these steps and can be rerun afterward. It does not bypass Windows prompts, restart the PC, or change a remote Docker context.

Subsequent launches reuse configuration, accounts, Docker volumes, and downloaded models. Setup uses the dedicated `querymind-desktop` Compose project and stops if another installation occupies ports 3000 or 8000. It never stops another app or replaces the existing development installation. This creates a fresh local installation on the new PC; existing accounts, notes, and external database credentials are not copied automatically. External databases still require their owner's connection credentials and network access.

For a read-only prerequisite check, run `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/setup-windows.ps1 -CheckOnly`. Use `-NoBrowser` for unattended setup. The execution-policy override applies to that PowerShell process only. To stop this installation while keeping its data, run `docker compose -p querymind-desktop down` from the project folder. Start Docker Desktop on future boots and run the launcher again.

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

On Linux/macOS use `.venv/bin/python -m pip install -r backend/requirements.txt`. `python scripts/dev.py` starts both installed services; Ctrl+C stops its children. A standard Node installation includes npm.

To add local AI, run Ollama and Qdrant privately, then pull the configured models:

```sh
ollama pull llama3.2:3b
ollama pull nomic-embed-text
docker run --rm -p 127.0.0.1:6333:6333 qdrant/qdrant:v1.20.2
```

Native Ollama normally listens on `http://localhost:11434`; the supplied Docker Ollama overlay uses `http://127.0.0.1:11435`. Qdrant uses `http://localhost:6333`. Set `OLLAMA_URL` to the service you started. Override server settings in `backend/.env`; never use a `NEXT_PUBLIC_` variable for these URLs or database credentials. Settings are read when the backend starts. The backend `/api/health/ready` endpoint checks services and model presence; Settings shows account, appearance, and database controls.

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

Passwords are collected with `getpass`; do not pass them as command-line arguments. Every member can access the configured shared Commerce workspace. Private connections are owner-scoped; organization membership and connection sharing remain unavailable. See [connection provisioning](ASSISTANT.md).

`/api/health/live` is an unauthenticated process probe; `/api/health/ready` is an authenticated dependency/model diagnostic. Production monitoring should use an internal authenticated readiness check. Preserve persistent volumes, plan backups and rotate credentials independently of image updates.

The included CI workflow runs backend tests, Compose configuration checks, TypeScript/build and Chromium journeys. It does not download a model or certify external services. [Ollama embedding API](https://docs.ollama.com/api/embed), [Qdrant filtering](https://qdrant.tech/documentation/search/filtering/), [SQLGlot qualification](https://github.com/tobymao/sqlglot/blob/main/sqlglot/optimizer/qualify.py), and the [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) document the service interfaces used here.
