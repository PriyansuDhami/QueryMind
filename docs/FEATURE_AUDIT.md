# QueryMind feature audit — 11 December 2026

The audit used real browser interactions, actual HTTP endpoints, synthetic private workspaces, installed Ollama models, networked Qdrant, and isolated MySQL/PostgreSQL containers. Existing user databases were not used for destructive testing.

## What was tested

| Area | Observed result |
|---|---|
| Authentication | Registration, sign-out, login, session checks, recovery from a temporary session-check failure and user isolation pass. |
| Dashboard | Actual counts, current connection, recent queries, loading/error/disconnected states and navigation pass. Practice totals grow with published questions. |
| SQL workspace | Read queries, joins, manual editing, reviewed table creation/changes, insertion/update/deletion, real constraints/errors, exact destructive confirmations, permission revocation and schema refresh pass. SQLite rebuild and index/view metadata checks pass. |
| Query helper | Real-model query generation, conversational refinement and saved conversation restoration pass. The refined query returns the actual requested row and columns. Explanations, actual EXPLAIN, diagnostic-based debugging and optimization endpoints respond successfully. Generated changes still require approval. |
| Search and saved examples | Actual embeddings, explicit successful-query verification, scoped schema-document indexing and retrieval-assisted generation pass using Qdrant. |
| Results | Tables, NULL handling, meaningful numeric charts, CSV download and clipboard copy pass. Numeric IDs alone no longer enable a misleading chart. |
| Schema map | Real nodes/FKs, search, highlighting, table details, refresh, automatic layout and the designer link pass. |
| Table designer | Create/add/rename SQL previews, draft saving/loading and restoring the draft's database pass. This remains a draft tool; actual changes are reviewed in SQL Workspace. |
| Practice | Existing sample/hidden-test grading, hints, explicit solutions, search/filtering, saved progress and mobile layout pass. CASE expressions are now accepted. |
| Daily practice | Today's problem, release dates, one new question per day, archive, private completion status, growing totals, missed-day catch-up, future-question protection and queue extension pass. All 30 supplied references pass four datasets. |
| Connections/settings | Personal database creation, live connection tests, database switching, permission changes, account details, service checks and sign-out pass. External credentials remain administrator-provisioned. |

## Fixes and simplifications

- Removed the decorative workspace switch, duplicate practice link and map Explore/Design toggle that did not provide distinct functionality. The real database selector and actual map controls remain.
- Fixed explanations for unsaved SQL being generated but hidden while the editor was open. Clarifications now open the conversation, and New clears previous results, explanations and plans.
- Fixed loading a table-design draft against the wrong selected database.
- Fixed CASE being rejected by the SELECT validator, preventing valid conditional-query exercises.
- Explained the first query, practice execution versus submission, and incomplete SQL errors. Advanced query tools remain available under a collapsed section.
- Added daily publication with stable IDs and persistent dates. Counts and Next/Previous navigation use the released bank instead of the old hardcoded total of 60.
- The local launcher checks occupied ports and waits for backend readiness before starting the frontend, addressing the earlier ECONNREFUSED startup messages.

The functional tools were retained because they support writing, inspecting, practicing or reviewing SQL. No promotional feature, leaderboard, notification system or dependency was added.

## Results

- **160 backend checks passed** in the default run. Its **65 conditional live checks were enabled separately and passed**: 61 MySQL Commerce checks, plus four MySQL/PostgreSQL adapter/model checks.
- **12 Chromium browser tests passed**, including actual inference, daily-question grading, charts/CSV/copy, map controls, draft restoration, desktop/mobile layouts and explanation visibility.
- **42 real-service HTTP workflow checks passed**, with zero failures. The ignored local execution report is `.tools/feature-audit.json`.
- Focused advanced-tool checks also confirmed that a debug proposal used the requested replacement ID, optimization returned an explicitly unbenchmarked SELECT, and neither proposal executed a write.
- TypeScript and the optimized production Webpack build pass. The project has no configured lint script.

These checks cover the application's exposed workflows and important failures; they do not establish correctness for every possible SQL statement or natural-language request. SQL Server remains experimental and untested against a live instance. The full production deployment topology, HTTPS, production Redis and hosted CI remain separate deployment gates.

## Daily question limit

The initial queue contains **30 additional original exercises**, released one per day in India time. This is a prepared queue, not unlimited automatic question creation or scraping. Previous problems remain available; the UI reports exhaustion honestly. [Daily practice documentation](DAILY_PRACTICE.md) explains the calendar, safe queue-extension command and verification.

## Running the app

```cmd
cd /d E:\QueryMind
.venv\Scripts\python.exe scripts\dev.py
```

Open `http://localhost:3000`. Keep the terminal running. The launcher waits for backend readiness and stops its own server process trees on Ctrl+C. If it reports an occupied port, use the existing app or stop that server before launching another copy. Ollama and Qdrant are required for helper/search features; daily practice, manual SQL and schema tools remain independent of inference.
