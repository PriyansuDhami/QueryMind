# QueryMind architecture

The browser calls only `/api` on its Next.js origin. Next.js rewrites to the private FastAPI origin. FastAPI owns authentication, authorization, database access, model calls, and retrieval. A deployment must assign a workspace only to users authorized for that workspace. The original seeded Commerce connection is shared and read-only. Private SQLite workspaces and administrator-provisioned external connections are owner-scoped; browser clients cannot register arbitrary hosts. See [the assistant architecture and limits](ASSISTANT.md). All personal history, drafts, progress, and RAG examples are user-scoped.

## Structure

`frontend/app` contains the application shell and seven modules; `frontend/components` contains editors, charts, and graph nodes. `backend/app` contains configuration, ORM models, authentication, schema inspection, query validation/execution, RAG, LangGraph, deterministic migrations, practice fixtures/grading, and MCP tools. `backend/migrations` manages application tables. `infra/mysql` initializes commerce data and least-privilege grants. `backend/tests` and `frontend/e2e` verify the contracts.

## Persistence

Application database: users → sessions, queries, drafts, progress, audit_events, owned database_connections, conversations/messages and operation_approvals. query_details stores operation, diagnostic and conversation linkage without replacing original query history. Query records include database_id and schema_hash. Progress has unique (user_id, question_id). practice_calendar and daily_questions persist the installation release dates and reviewed question snapshots; only due questions enter the list, count, detail and grading APIs. Sessions store SHA-256 hashes of random opaque tokens; passwords use Argon2. Qdrant stores only explicitly verified, successfully executed queries with user_id, database_id, schema_hash filters. The model receives schema and approved examples, never result rows.

Commerce schema: customers(id, name, email, city), products(id, name, category, price), orders(id, customer_id → customers.id, order_date, status, total), order_items(id, order_id → orders.id, product_id → products.id, quantity, unit_price).

## API contracts

All JSON routes are under `/api`; errors use `detail`, usually a string, with structured operation diagnostics for failed execution. Pydantic request schemas and route definitions are discoverable at `/docs` and `/openapi.json`; a generated snapshot is saved in `docs/openapi.json`. The response shapes are described below and in the typed frontend client.

| Method | Route | Contract |
|---|---|---|
| POST | /auth/register | name, email, password → user + HttpOnly session |
| POST | /auth/login | email, password → user + session |
| POST | /auth/logout | invalidate current session |
| GET | /auth/me | current user |
| GET | /dashboard | user statistics, recent queries, connection |
| GET | /schema | live allowlisted tables, columns, foreign keys, fingerprint |
| GET/POST/PATCH | /connections, /connections/{id} | list/create owned SQLite workspaces; rename/restrict connection permissions |
| POST | /connections/{id}/test | live scoped introspection test |
| POST | /connections/{id}/documentation | index explicitly supplied scoped documentation |
| POST | /assistant/chat | persistent user/connection conversation → clarification or validated proposal |
| GET | /conversations, /conversations/{id} | owned conversation summaries/messages |
| POST | /operations/preview | SQL and database_id → exact plan, warnings and expiring approval |
| POST | /operations/execute | single-use approval_token, approved=true, typed confirmation → actual result |
| POST | /assistant/plan | validated SELECT → actual EXPLAIN and model explanation, no benchmark claim |
| POST | /assistant/generate | question → validated query record; never executes |
| POST | /queries/execute | sql, approved=true, optional query_id → columns, rows, duration |
| POST | /queries/{id}/verify | verify successful owned query, promote to scoped retrieval |
| POST | /queries/{id}/explain | explicitly requested model explanation |
| POST | /queries/highlight | sql → referenced tables and columns |
| GET | /history | owned query history |
| PATCH | /history/{id} | feedback |
| POST | /designer/preview | structured create/add/rename design → SQL + warnings |
| POST/GET | /designer/drafts | save/list owned migration drafts |
| GET | /practice | published core/daily question summaries + owned progress |
| GET | /practice/daily | today's released question, India-time date and next release timestamp |
| GET | /practice/{id} | public problem, schema, sample data, expected output |
| POST | /practice/{id}/run | sql → sample output only |
| POST | /practice/{id}/submit | sql → hidden-test grading + persisted progress |
| GET | /practice/{id}/solution | explicitly requested reference and explanation |
| GET | /health/live, /health/ready | process and dependency readiness |

## Development sequence and gates

1. Foundation: register/login/session isolation and database connectivity tests.
2. Explorer: actual metadata and allowlist tests; graph reflects only actual foreign keys.
3. Assistant: AST security tests, read-only execution, retry tests and scoped retrieval filter tests. Real model/service smoke tests require running Ollama/Qdrant.
4. Designer: deterministic SQL and constraint tests. Designer drafts remain non-executing; authorized DDL is previewed and approved through SQL Workspace.
5. Practice: execute every reference against sample and hidden fixtures, grade alternatives, duplicates, NULLs and ordering.
6. Optional: on-demand explanation/highlighting. AI-generated questions and production custom-schema practice remain deferred.
7. Deployment: backend tests, TypeScript/build, browser journeys, then Docker smoke tests where Docker is available.

SQLite mode is an actual local development database and sandbox, not an API mock. Docker uses MySQL for commerce and application data. The practice engine deliberately uses isolated in-memory SQLite with SQLGlot MySQL-to-SQLite transpilation, VM step/deadline limits, and read-only authorizers. MySQL-specific functions unsupported by that sandbox return an execution error. No SQL from practice touches the connected workspace.

## Security boundaries

SQLGlot qualification validates all scopes and columns. A conservative function allowlist rejects file access, sleeps, UDFs, session functions and dynamic table sources. LIMIT and an execution deadline bound reads; MySQL uses a SELECT-only account and read-only transaction. SQLite adds a read-only URI and authorizer. All query statements are revalidated immediately before execution. The legacy query endpoint remains SELECT-only. The new operation endpoint applies only an explicitly approved, validated, single-use plan on its bound connection; destructive operations require typed confirmation. HTTP mutations require same-origin requests; authenticated cookies are HttpOnly/SameSite Strict. Redis fixed-window limits are required in production. Infrastructure ports are private; no credentials or Ollama URL enter the browser.
