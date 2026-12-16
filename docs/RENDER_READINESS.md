# Render deployment and health monitoring

Status, 16 December 2026: **Render CLI access is verified; deployment awaits durable storage**. The user selected **My Workspace**, and a fresh service listing confirmed it is empty. No Render service, monitoring schedule, or Vercel endpoint change has been created by this preparation. The existing PC installation is untouched. The checker is ready to use after a suitable backend is online.

The user asked to continue and delegated the choice of setup. The selected priority remains preserving data with no unapproved charges. Connector authentication failed, but the official Render CLI v2.44.0 was downloaded, verified against the official SHA-256 checksum, and authenticated successfully through its browser flow. Credentials are stored under ignored `.tools/render-auth`; never print or commit them. No paid plan, temporary database, or disposable deployment was selected.

Neon is now connected, and its `Priyansu` organisation was verified to be on the free plan. Project discovery through the integration failed with a transport error. The official Neon CLI v9.19.2 fallback authenticated successfully, with credentials kept under ignored `.tools/neon-auth` in the `querymind-deploy` profile. Its project listing confirmed the organisation is empty. No project has been created yet.

Offline PostgreSQL migration preview support has been repaired and tested; this is SQL generation only, not a live database migration. `MIGRATION_DATABASE_URL` now optionally supplies the direct connection for Alembic, while `APP_DATABASE_URL` can supply a pooled runtime connection. If the migration setting is omitted, existing installations retain their application database URL for migrations. A real connection, branch migration check and durability verification are still required. Personal SQLite workspace storage and inference remain additional deployment gates.

## External storage candidates checked

These are partial building blocks, not a verified complete deployment:

| Service | Possible role | Remaining requirement |
| --- | --- | --- |
| [Neon Free](https://neon.com/pricing) | Persistent PostgreSQL for application metadata, with a no-card free plan | Actual account, SQLAlchemy/Alembic migration checks and backups; this does not preserve personal SQLite files |
| [Upstash Free](https://upstash.com/pricing/redis) | Redis-compatible rate limiting | Account-owned TLS connection and compatibility checks for the existing atomic Lua limiter |
| [Qdrant Cloud Free](https://qdrant.tech/documentation/cloud/getting-started/) | Persistent retrieval/documentation collections, with no card required for a free cluster | Account, scoped API key, import/backup and readiness verification |

Personal SQLite workspace persistence and remotely reachable Ollama inference remain unsolved for the unchanged application on Render Free. Moving workspaces to another database engine would require implementing and testing isolation, permissions, schema creation, execution and exports; do not claim that an application PostgreSQL database alone solves this. Ollama cannot simply share the free web service's small memory allocation with the full existing stack. Existing AI functionality is retained in the source.

## Why keeping the service awake is not sufficient

Render Free loses local files when a service spins down, restarts or redeploys, and cannot attach a persistent disk. QueryMind currently stores personal databases in local SQLite files, in addition to its application database for users, notes, connections, history and practice progress. Merely moving the application database elsewhere does not preserve those personal files.

The complete stack also includes Redis, Qdrant and Ollama. A 512 MB web service is not sufficient to run them all together. Render's free PostgreSQL database expires after 30 days, so it must not be represented as a permanent free storage solution. [Render free plan](https://render.com/docs/free), [compute resources](https://render.com/pricing)

A deployment that satisfies the current requirement needs:

- Durable application storage for accounts, sessions, notes, progress, history and connection metadata.
- Durable personal database files, including SQLite's locking and transaction behavior; a remote object-storage bucket is not a drop-in SQLite filesystem.
- A stable private connection-encryption key, preserved separately from disposable container storage.
- Persistent Qdrant documentation/vector data, plus reachable model and rate-limit services.
- Backups and a verified restoration procedure, plus restart/redeploy tests showing no loss of saved data.

The current single-service Render Free deployment cannot supply all of that without additional services or application changes. Do not bypass production checks, silently switch to development mode, remove functionality, or promise persistence based on periodic pings. Leave the working frontend/backend configuration unchanged until a full candidate passes these checks.

## Prepared checker

`scripts/check_health.py` makes a lightweight, unauthenticated GET request to `/api/health/live`. It expects HTTP 200 and JSON `{"status":"ok"}`; a host's HTML startup page does not count as success. It retries up to three times for cold starts, then exits with a nonzero code on failure. It performs no SQL, login, model inference or writes, and does not log response bodies or credentials.

After a real backend is available, this **PowerShell** command checks its public API from your PC. Replace the placeholder with its actual HTTPS origin. It checks once, with bounded retries; it does not install a background task.

```powershell
Set-Location E:\QueryMind
.\.venv\Scripts\python.exe scripts\check_health.py --url https://YOUR-SERVICE.onrender.com
```

The public liveness endpoint only proves the API process responds. Verify authenticated `/api/health/ready` and actual user workflows separately; do not give an external monitor user credentials.

## External monitoring, after persistence is verified

An external checker can reduce inactivity-related cold starts; it does not guarantee uptime or preserve data. Render documents 750 free instance hours per workspace each month and may restart free services. Keeping a service active consumes those hours. [Render limits](https://render.com/docs/free)

UptimeRobot currently offers a free account without a credit card and five-minute HTTP checks. Once the API URL is verified, configure **one** HTTP monitor for `https://YOUR-SERVICE.onrender.com/api/health/live`, use a five-minute interval, and require HTTP 200. Add a JSON/status keyword check if the selected free interface supports it. Choose your own alert preferences privately; no alert recipient or outbound messages have been configured here. Observe the provider's fair-use rules. [UptimeRobot free monitoring](https://uptimerobot.com/free-uptime-monitoring/)

The monitor must run outside the sleeping Render container. A script on your own PC works only while that PC is on and connected. Render's internal health checks are for service health, not an external keep-awake schedule.

Do not use frequent scheduled GitHub Actions in this private repository for this task: a run every ten minutes is about 4,320 jobs per 30 days and each private hosted-runner job is rounded up to at least a billable minute. That can exhaust included CI minutes needed for actual testing. [GitHub job execution billing](https://docs.github.com/en/actions/how-tos/monitor-workflows/view-job-execution-time)

## Conditions to resume deployment

1. Select a persistent host/storage arrangement that fits the user's no-card, zero-hosting-cost requirement, or explicitly revise that requirement.
2. Connect the deployment account without sharing keys or passwords in chat.
3. Verify the existing backend, all dependencies and every persistent data location.
4. Test restart, redeploy and restore before connecting Vercel or scheduling checks.

Until these conditions are met, the checker remains an inactive tool; QueryMind has not been moved to Render.
