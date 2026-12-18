# QueryMind

A database workspace for writing SQL, inspecting schemas, and learning DBMS concepts.

![QueryMind dashboard](docs/screenshots/dashboard-overview-desktop.png)

## Features

- SQL editor with query review, approval, results, CSV export, and recent-query reopening.
- Live database map, table details, and migration drafts.
- Private connections with permissions for supported reads and writes.
- SQL practice with 375 core exercises across 69 topics, at least seven exercises per topic, sample data, hints, saved drafts, and hidden test cases. Topic filters and 20-row pages keep the bank manageable. Daily questions are released from a reviewed queue at midnight India time.
- Study Notes: 34 searchable chapters covering database fundamentals, relational design, SQL, window functions, transactions, internals, security, and GraphQL, with worked examples, revision questions, and optional private chapter notes.
- Optional local SQL assistance using Ollama, live schema tools, and scoped retrieval.

## Run locally

On a new Windows PC, double-click **Start QueryMind.cmd**. It installs Docker Desktop if needed, prepares the database and models, and opens the app. Python and Node run inside Docker. Windows may require administrator approval, WSL setup, or a restart; rerun the launcher afterward. See [first-run setup](docs/SETUP.md#windows-first-run-setup).

For manual development, install Python 3.12+, Node 24, and npm. From the project root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd frontend
npm ci
cd ..
python scripts\dev.py
```

Open [localhost:3000](http://localhost:3000). The API runs on port 8000. The launcher waits for the API before starting the frontend.

Local mode uses SQLite. Manual SQL, schema inspection, study notes, and practice do not require model inference. For local assistance, follow the [Docker Ollama setup](docs/DOCKER_OLLAMA.md); it also explains the model service and Qdrant configuration.

To run the API and its supporting services in Docker while keeping existing local accounts and notes, follow the [Docker backend setup](docs/DOCKER_BACKEND.md).

For full Compose setup, environment variables, and deployment instructions, see [Setup](docs/SETUP.md). Keep generated environment files and database credentials out of Git.

## Getting started

1. Create an account and open **Study Notes** if databases are new to you.
2. Open **Practice Mode** for exercises with their own schemas and sample data.
3. Use **SQL Workspace** to query the active connection. Review generated or written SQL before approving execution.
4. Inspect relationships in **Database Map**. **Table Designer** saves migration drafts for review.
5. Select **Account settings** in the profile control at the bottom of the sidebar to create or manage a personal database, change appearance, or sign out. On phones, open the navigation menu first.

The sidebar contains six main tools. Query History and duplicate Settings shortcuts are removed; recent queries open directly in SQL Workspace. Both themes use restrained backgrounds and short transitions, with reduced-motion support.

The shared Commerce workspace is read-only. Personal workspaces, history, drafts, and practice progress are account-scoped. Study SQL uses teaching tables unless stated otherwise; examples are not automatically installed or executed.

## Project layout

```text
frontend/app/                 Next.js routes
frontend/components/modules/  Workspace screens and study reader
frontend/lib/                 API client, study content, shared utilities
frontend/e2e/                 Browser tests
backend/app/                  FastAPI, authentication, SQL validation, practice
backend/migrations/           Application database migrations
backend/tests/                Unit and integration tests
infra/                        Database seeds and local service configuration
scripts/                      Configuration, development launcher, verification
```

## Checks

```powershell
cd backend
..\.venv\Scripts\python.exe -m pytest tests -q
cd ..\frontend
npm run typecheck
npm run build
npm run test:e2e
```

Start the application before browser tests. Live-model and external-database checks need their documented services. See [verification](docs/VERIFICATION.md), the [feature audit](docs/FEATURE_AUDIT.md), and [study notes checks](docs/STUDY_NOTES.md) for scope and limits.

## Deployment

[Open the deployed application](https://querymind-preview.vercel.app/). Vercel serves the frontend and proxies `/api/*` to the existing Docker backend on Render. Neon PostgreSQL stores cloud accounts, notes, practice progress, and personal workspace data. This is a separate cloud installation; PC accounts and notes were not copied.

The public core workflows do not require a PC or tunnel to stay online. Hosted Ollama and Qdrant services are not configured; optional local assistance remains available through the documented Docker setup. Render Free may idle or restart, and free service limits still apply. The requested UptimeRobot monitor has not been confirmed active.

For Vercel, use `frontend` as the root and set the server-only `API_INTERNAL_URL` to the HTTPS backend. See [Render deployment](docs/RENDER_DEPLOYMENT.md), [CI/CD](docs/CI_CD.md), and [deployment connections](docs/DEPLOYMENT_CONNECTIONS.md) for the current setup.

For a fresh Docker backend on an Oracle Always Free VM, follow the staged [OCI deployment guide](docs/OCI_ALWAYS_FREE.md). It covers free-tier checks, SSH, HTTPS, persistent data, verification and optional GitHub deployment automation. Cloud provisioning and runtime verification are still pending.

See [interface refinement](docs/INTERFACE_REFINEMENT.md), [architecture](docs/ARCHITECTURE.md), [SQL assistant behavior](docs/ASSISTANT.md), [practice catalog](docs/PRACTICE_CATALOG.md), and [daily question scheduling](docs/DAILY_PRACTICE.md) for implementation details. SQL Server support remains experimental. The frontend and core API are deployed; hosted model/retrieval functionality remains pending.

## Deployment connections

See the [deployment diagram and verified status](docs/DEPLOYMENT_CONNECTIONS.md) for GitHub, Vercel, Render, Neon, Docker dependencies and monitoring. The diagram distinguishes verified live connections from pending model hosting and monitor activation.
