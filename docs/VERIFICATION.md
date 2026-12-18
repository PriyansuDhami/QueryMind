# QueryMind verification

## Current checks — 18 December 2026

- Backend: 517 passed, 380 optional integration checks skipped. Every one of the 375 core practice references passes the sample and three hidden datasets; independent expected outputs cover important edge cases.
- Frontend: TypeScript and optimized production build passed. The final navigation cleanup passed 31 browser scenarios, with two optional model scenarios skipped.
- [Deployed interface CI](https://github.com/PriyansuDhami/QueryMind/actions/runs/50243332981): backend, browser, and Vercel deployment jobs all succeeded.
- Live checks: all eight existing routes, six main navigation links, no Query History shortcuts, mobile account-settings dismissal, themes, bounded motion, reduced motion, and no phone overflow passed.
- Cloud persistence checks reread the existing synthetic account, note, and personal table after deployment. Local user data was not used for these checks.

Hosted Ollama/Qdrant services are not configured. Optional native database/model tests were not enabled for this update. The Windows Docker issue and installation on a fresh PC were not reverified. UptimeRobot activation is still unconfirmed. See [deployment connections](DEPLOYMENT_CONNECTIONS.md) for current infrastructure; older test counts below are historical evidence.

## Earlier reports

Earlier beginner usability pass: **163 backend tests and 16 browser tests passed**, with TypeScript/build checks. The 65 optional remote gates were not rerun for this change. See [beginner usability](BEGINNER_USABILITY.md).

Checks recorded on 11 December 2026: **160 backend checks**, **65 separately enabled live checks**, **12 browser tests**, and **42 real-service HTTP workflow checks** passed. See the [feature audit](FEATURE_AUDIT.md) and [daily practice](DAILY_PRACTICE.md) for changes and limitations.

The report below records the earlier 28 November baseline.

Verified locally on 28 November 2026 against the existing application, isolated synthetic databases and actual local services. No user database was used for destructive tests. Detailed features, changed files, security boundaries and commands: [database assistant upgrade](ASSISTANT.md).

## Backend checks

- 125 passed, 65 opt-in tests skipped in the default run. The 65 were separately enabled and passed: 61 actual MySQL Commerce checks plus four actual MySQL/PostgreSQL adapter/model checks.
- Operation tests cover reviewed CRUD/DDL, constraints and SQLite rebuilds with data preservation, indexes/views, schema refresh, row budgets and rollback, genuine database errors, approval expiry/single-use/schema drift/permission drift, cross-user/database isolation and hidden-trigger permission enforcement.
- Conversation tests cover clarification, follow-up refinement of unexecuted CREATE, fresh live schema, actual diagnostics, ordering/isolation, validation retries, real EXPLAIN, and avoiding application DB locks during inference. An incomplete UPDATE is allowed to ask for replacement values; clear destructive requests generate a preview and defer confirmation to the approval UI.
- Existing authentication, API contracts, practice grading and migration round-trip checks pass. MCP uses actual stdio transport. Unit tests use deterministic model doubles where needed; separate live inference gates use actual Ollama.
- Actual MySQL 8.4 and PostgreSQL 17 containers: introspection, CREATE, constraints/FKs, ALTER/add/rename/type changes, indexes, INSERT, SELECT joins/grouping/subqueries, UPDATE, DELETE, access boundaries and MCP. The 61 legacy MySQL tests include reader grants and sample-result parity for all 60 practice references.

## Real inference and retrieval

The complete SQLite HTTP workflow passed using installed `llama3.2:3b`, `nomic-embed-text` and networked Qdrant:

1. Bare CREATE asks for fields.
2. Specified fields produce CREATE without executing it.
3. Follow-up adds email while preserving earlier fields; explicit approval creates the table.
4. Approved INSERT creates an actual row; natural-language SELECT returns the expected name/email.
5. Explicit successful-query verification generates a real embedding and stores the scoped example in Qdrant.
6. Natural-language ALTER adds age; UPDATE modifies the requested record; grouped SELECT returns the actual count.
7. DELETE and DROP require the displayed typed confirmation and execute only after approval.
8. Explorer introspection confirms the table no longer exists.

The passing structured report is saved locally as `.tools/assistant-live-report.json` (ignored because it contains task-local identifiers). Separate actual Llama CREATE/SELECT generation checks also passed for MySQL and PostgreSQL. These establish exercised workflows, not universal language accuracy or guaranteed performance.

## Frontend checks

All nine Chromium browser tests pass together. TypeScript and the optimized Next.js Webpack build pass. No lint script is configured. Chromium covers real registration, SQL approval/cancel/Escape, result table/chart/CSV, schema highlighting, table-designer drafts, practice execution/grading, history/feedback, logout and mobile navigation. New journeys cover private connection switching, write approval, live explorer refresh, permission revocation and actual conversational model generation followed by UI approval. Desktop and 390px mobile screenshots were inspected.

The combined suite initially hit the default 120-request/minute limit and exposed a transient-session-error bug. Temporary errors now display a retry instead of a sign-in form. Synthetic E2E servers use `API_REQUESTS_PER_MINUTE=1000`; authentication/model limits remain 12/minute and the normal API default remains 120. CI uses the same test-only server setting. The added browser regression simulates the 429 response and retries the actual session endpoint.

## Containers and configuration

Both Linux API and frontend images built successfully. A missing pair of optional Linux dependencies in the existing npm lockfile was repaired without adding an application dependency. The API image includes unixODBC for importing pyodbc.

Isolated API/frontend containers started successfully and passed authentication, application migration, private SQLite workspace creation, token-approved CREATE/INSERT/SELECT and actual schema refresh, both directly and through the frontend proxy. Compose YAML contract checks and actual `docker compose config --quiet` pass.

## Remaining verification limits

- SQL Server has an experimental adapter but no live SQL Server verification. Vendor ODBC drivers and SQL Server plan retrieval are not supplied/enabled.
- The complete six-service production Compose topology, production Redis, HTTPS/proxy policy, host backups and multiworker deployment still require deployment validation. The isolated Linux smoke test used local development SQLite state and did not certify this production topology.
- Optimization suggestions are not measured improvements. EXPLAIN is actual, but ANALYZE/benchmark execution is not performed.
- At this historical baseline, no hosting publication, GitHub push or hosted CI execution had occurred. The current hosted deployment is documented above.
- Small local models can still return an invalid or mistaken proposal; validation can reject it after three attempts. Review semantic intent before approving. A passing synthetic workflow is not a general accuracy guarantee.

Reproduction commands and service requirements are in [ASSISTANT.md](ASSISTANT.md). The test-created containers and servers can be stopped without touching existing Ollama/Qdrant or the user's original development servers.
