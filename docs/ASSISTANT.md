# Database assistant upgrade

Updated 28 November 2026. This extends the existing QueryMind application. Authentication, routes, practice grading, dashboard, history, designer drafts, Ollama/Llama, LangGraph, MCP and Qdrant remain in place.

## Using the workspace

Create a personal SQLite database in Settings, or select an administrator-provisioned connection in the header. Connections have independent permissions and schema scopes. The original shared Commerce connection remains SELECT-only. Every installation member still has access to that shared connection; do not point it at data that all members must not see.

The assistant stores conversations per user and connection. Ask for a table, provide its fields, then refine the unexecuted proposal in subsequent turns. Once approved, later structural changes use the actual updated schema. All messages are persisted; the most recent 20 messages enter the model context. A connection switch clears transient proposals/results and cannot reuse the previous database's conversation or approval.

Natural-language and manual SQL both produce validated previews. Review SQL, affected objects, warnings and all execution steps before approving. ALTER, DELETE, DROP and TRUNCATE require the displayed typed confirmation. Generation never executes SQL. The model may still misunderstand a request; review its proposed SQL. Failed generation, unavailable services and database errors are shown explicitly.

## Supported operation boundary

| Operation | Accepted scope |
|---|---|
| SELECT | Authorized tables/views, qualified columns, joins, aggregates and subqueries; 500-row default cap |
| CREATE | Explicit table columns and supported constraints, indexes, SELECT-backed views |
| ALTER | One add/rename column, rename table, column type change, or add primary/foreign/unique constraint |
| INSERT | Explicit column list and literal VALUES; up to the configured mutation budget |
| UPDATE / DELETE | One table, mandatory WHERE, no joined/subquery mutations |
| DROP | One table/view, without CASCADE |
| TRUNCATE | One table; SQLite uses reviewed DELETE and does not reset sequences |

The default mutation budget is 1,000 rows. No scripts, arbitrary SQL commands, stored procedures, administrative commands, trigger creation, user-defined functions, cross-database access or cascading DROP are exposed. The existing designer remains a draft tool; reviewed execution is available in SQL Workspace.

SQLite cannot directly add several constraints or change column types. QueryMind displays a transactional rebuild plan, copies data, checks constraints and restores indexes. Rebuilds are rejected when incoming foreign keys, triggers or partial table scope make them unsafe. Type conversion follows SQLite affinity and may change values; inspect the warning before approval.

## Architecture and security

- `connections.py` resolves an owned connection or the explicitly shared Commerce connection. HTTP accepts a personal workspace name, never an arbitrary URL/path. External databases are provisioned by an administrator with explicit schemas and separate reader/writer credentials. The application database is excluded from provisioning.
- The credential vault encrypts connection configuration with Fernet. Set a stable `CONNECTION_ENCRYPTION_KEY` in production. Development generates an ignored local `backend/data/connection.key`; preserve it along with the application DB and workspace files. Losing the key prevents decrypting stored connections.
- `schema.py` introspects actual schemas, tables, views, columns, types, PK/FK/unique constraints and indexes. MCP uses a fixed server executable and private server-supplied connection context. Models cannot select hosts, launch commands or grant permissions.
- `conversations.py` uses live metadata every turn, actual execution status/errors and validated examples. Unexecuted CREATE proposals remain proposals. Network/model calls run outside the application DB transaction; a version check rejects conflicting conversation saves.
- `operation_validation.py` validates a single dialect-specific AST and authorized objects/columns. `operations.py` binds an expiring, single-use approval to the user, connection, exact plan, schema fingerprint and permission configuration. Execution accepts the token, not substituted SQL. Schema/permission drift requires a new preview.
- Reads use the reader connection. Writes use the dedicated writer; SQLite also enforces an authorizer, deadline/VM budget and transactional row limits. Hidden triggers cannot silently bypass operation permissions. MySQL requires InnoDB for bounded mutations. MySQL DDL may commit implicitly; the UI warns that rollback cannot be guaranteed. Interrupted remote commits can have an uncertain outcome and must be checked before retrying.
- Query diagnostics and approvals remain scoped to their user/database. Passwords/DSNs are redacted from public connection details and errors. Query results are not automatically sent to the model. User-entered prompts, SQL and documentation may of course contain information the user supplies.
- Qdrant retrieval uses user ID, database ID and schema fingerprint. Only successful, explicitly verified SELECT queries become examples; documents are explicitly submitted in Settings. Schema changes invalidate prior examples/documents; reindex relevant documentation after DDL. Retrieval never overrides live schema or authorization.
- SQL plans use actual SQLite EXPLAIN QUERY PLAN, PostgreSQL EXPLAIN FORMAT JSON or MySQL EXPLAIN, without ANALYZE. Optimization suggestions are not measured speedups.

Migration `0002` adds owned connections, conversations/messages, approvals and query details without removing the original history. Bootstrap adopts the original application schema and upgrades it. Back up existing installations before migration. Compose persists `/app/data`, including the development key and personal workspace files.

## Dialect verification and remaining limits

SQLite, MySQL 8.4 and PostgreSQL 17 were exercised against actual databases. MySQL/PostgreSQL tests cover introspection, constraints/indexes, create/alter/rename/type changes, insert/update/delete, joins/grouping/subqueries, authorization and MCP. Actual Llama inference generated CREATE/SELECT proposals for both remote dialects. The complete conversational HTTP and browser approval journeys were exercised on SQLite.

SQL Server has a SQLGlot/SQLAlchemy/pyodbc adapter but **has not been tested against a SQL Server instance**. It is marked experimental. A suitable vendor ODBC driver must be installed separately; installing pyodbc/unixODBC alone does not supply it. SQL Server plan retrieval is explicitly disabled. Do not treat this adapter as certified support.

Not implemented: organization memberships, sharing private connections, browser entry of arbitrary remote credentials, password recovery/SSO/account lifecycle administration, generated custom-schema practice exercises, automatic benchmark certification, or arbitrary database migrations. The 60 original practice exercises remain an independent sandbox. The full six-service production Compose topology, production Redis/HTTPS and deployment hosting require their own deployment validation.

## Running locally

From the repository root, with Python 3.12 and Node 24 installed:

```powershell
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend
npm ci
cd ..
.venv\Scripts\python.exe scripts\dev.py
```

Use the existing local services if already running. Configure server-only settings in `backend/.env`. Ollama must have `llama3.2:3b` and `nomic-embed-text`; Qdrant defaults to localhost:6333. Model unavailability produces an error, never a mock completion. Production additionally requires a separately managed application DB, secure cookies, Redis, a persistent encryption key and private/TLS service connections. Run application migrations once before starting production workers.

For an external connection, set reader/writer DSNs in secret environment variables, then run from `backend`:

```powershell
..\.venv\Scripts\python.exe -m app.manage add-connection member@example.com --name University --read-url-env UNIVERSITY_READER_URL --write-url-env UNIVERSITY_WRITER_URL --schema university --operations SELECT CREATE ALTER INSERT UPDATE DELETE DROP TRUNCATE
```

The member must already exist (`python -m app.manage create-user member@example.com`). DSNs are SQLAlchemy URLs, with passwords URL-encoded and provider TLS options configured. The reader must be SELECT-only; the separate writer must have only the required privileges on the explicit schema. MySQL's schema argument is its configured database name. Remote users can reduce their stored permissions through Settings; additional privileges require administrator provisioning.

## Reproducing verification

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q --basetemp ..\.tools\pytest-fresh
cd ..\frontend
npm run typecheck
npm run build
$env:E2E_BASE_URL='http://localhost:3000'
$env:E2E_LIVE_AI='1'
npx playwright test --workers=1
cd ..
.venv\Scripts\python.exe scripts\verify_assistant.py --api http://localhost:8000/api
```

Use a fresh pytest temp directory per run on Windows. Browser tests require the running frontend/API, enabled registration and synthetic Commerce seed; the opt-in AI test also requires real inference. The HTTP workflow creates a fresh synthetic account and personal workspace, checks actual rows, and writes `.tools/assistant-live-report.json` only after every step passes. Run these against development data.

For the synthetic E2E API process, set `API_REQUESTS_PER_MINUTE=1000` before starting it so a rapid combined suite does not exhaust the ordinary 120-request/minute budget. CI uses this setting. Authentication and model limits remain 12/minute; normal installations retain the default API limit.

Separate isolated MySQL/PostgreSQL gates:

```powershell
.venv\Scripts\python.exe scripts\integration_environment.py
docker compose --env-file .tools/integration.env -f infra/integration-compose.yml up -d --wait
.venv\Scripts\python.exe scripts\integration_environment.py legacy
.venv\Scripts\python.exe scripts\integration_environment.py ai
docker compose --env-file .tools/integration.env -f infra/integration-compose.yml stop
```

This project uses dedicated loopback ports 53306 and 55432, synthetic schemas and generated ignored secrets. It does not modify the installation's existing database. Keep the generated secrets/volumes together; deleting volumes destroys only this isolated test data.

## Files changed

Backend modules: `config`, `models`, `db`, `bootstrap`, `connections` (new), `schema`, `operation_validation` (new), `operations` (new), `conversations` (new), `assistant_api` (new), `ai`, `mcp_server`, `rag`, `main`, `manage`, `designer`; migration `0002_assistant`; requirements and Dockerfile. New operation/conversation/live-dialect tests and updated migration contracts cover the new boundary.

Frontend: connection context/manager and schema browser; shell, assistant and its CSS, SQL editor, schema map, selected-connection dashboard/history/designer/settings, typed API/shared styling; transient session-error retry; browser journeys and lockfile. Existing routes/authentication/state conventions are retained, with scoped connection state added.

Infrastructure/scripts/docs: persistent data volume and key configuration, integration Compose/seed grants, isolated integration environment helper, live assistant verifier, configure script, browser CI request-budget setting, README, architecture, verification and OpenAPI snapshot. No new frontend dependency was added; PostgreSQL and ODBC Python drivers support the new adapters.
