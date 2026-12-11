# Local backend in Docker

The local API now runs as `querymind-backend-1`, alongside Docker Ollama, Redis, and the existing Qdrant container. The Windows frontend continues at `http://localhost:3000`, proxying `/api` to the Docker API on loopback port 8000.

This mode preserves the existing SQLite installation: `backend/data` is mounted at `/app/data`, including accounts, sessions, notes, practice progress, history, workspace files, and the local credential-vault key. It does not switch these accounts to the separate MySQL application database used by the full Compose stack. Managed private connections derive their file location from the current workspace root, so saved Windows paths also work inside Linux containers.

## Start

Docker Desktop must be running. From the repository root:

```powershell
python scripts/start_docker_backend.py
cd frontend
npm run dev
```

The helper starts Redis and Ollama, reuses the existing Qdrant container and volume, joins it to the app network, then builds and starts the API. On a fresh installation it creates a persistent Qdrant container with no host port. Existing Ollama models remain in their volume. If the models have never been installed, run:

```powershell
docker compose -f docker-compose.yml -f infra/ollama-local.yml run --rm model-init
```

The local overlay assumes the installation uses `backend/data/connection.key`, as this one does. Installations with a separately configured vault key must explicitly configure the same key for the API rather than replace it.

Stop the old native API before the first switch: the native API and Docker API cannot both bind port 8000. Do not run `scripts/dev.py` while the Docker API is active; that launcher starts a native API as well. Use the frontend-only command above.

## Inspect or stop

```powershell
docker compose -f docker-compose.yml -f infra/ollama-local.yml -f infra/backend-local.yml ps
docker compose -f docker-compose.yml -f infra/ollama-local.yml -f infra/backend-local.yml logs --tail=50 backend
docker compose -f docker-compose.yml -f infra/ollama-local.yml -f infra/backend-local.yml stop backend redis
```

Stopping preserves data. Ollama and Qdrant can remain running independently. Containers use restart policies so they can resume when Docker starts; the PC still has to be on. For this local mode, consistently include the overlay: starting the base Compose backend alone selects its separate MySQL configuration.

## Vercel preview

Containerizing the backend does not give it an internet address. The planned temporary preview still needs a tunnel to the API and the resulting HTTPS origin configured as Vercel's server-only `API_INTERNAL_URL`. Only the API needs a tunnel; Ollama, Redis, Qdrant, and database files do not need public endpoints. Vercel access, allowed frontend origins, and secure cookie settings must be configured before the preview is verified.

The optional `preview` Compose profile provides a separate `preview-api` on loopback port 8002 with secure cookies and its own `querymind_preview_data` volume. It does **not** mount the existing local data directory. The public demo starts with sample Commerce data and separate registrations; local accounts and notes are not copied into it. `PREVIEW_ORIGIN` must match the exact Vercel frontend origin before browser mutations are allowed. See [Vercel preview](VERCEL_PREVIEW.md).

## Verification

The API, Redis, and Ollama containers became healthy. Existing user, notes, query, progress, and connection counts matched the pre-switch backup exactly. The frontend's existing authenticated session continued working through the Docker API. Backend checks: 173 passed, 65 optional external gates skipped, including regression cases for moved managed workspace paths. Five browser checks passed through the Docker API, including practice grading and optional notes. The full real Ollama workflow passed clarification, CREATE/refinement, INSERT, SELECT, ALTER, UPDATE, aggregation, DELETE, DROP, embeddings, and verification. The one-command startup helper was exercised successfully.
