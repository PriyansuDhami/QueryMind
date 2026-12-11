# Ollama in Docker

For the API, Redis, Qdrant, and Ollama together while preserving local accounts, use the [Docker backend setup](DOCKER_BACKEND.md). The commands below remain useful for Ollama alone.

The existing local Windows application can use Docker Ollama through a loopback-only port. The complete Compose stack uses the service's internal Docker hostname.

| Application location | Ollama URL |
|---|---|
| Windows backend using `scripts/dev.py` | `http://127.0.0.1:11435` |
| Backend in the full Compose stack | `http://ollama:11434` |

The Windows Ollama installation can keep using port 11434. Models stored in Docker use the persistent `querymind_ollama_data` volume. This setup starts only Ollama and its model-initialization job; it does not replace the local application database or start a second frontend/API.

## Start Docker Ollama

From the repository root, run `python scripts/configure.py` once if the root `.env` does not exist. The configurator creates random Docker database credentials and refuses to overwrite existing secrets. It does not print secret values.

```powershell
docker compose -f docker-compose.yml -f infra/ollama-local.yml up -d --wait ollama
docker compose -f docker-compose.yml -f infra/ollama-local.yml run --rm model-init
```

The model initialization job pulls `llama3.2:3b` for generation and `nomic-embed-text` for embeddings. The first download can be large. This installation can reuse its existing Windows model files by copying only the model cache into the Docker volume; private Ollama identity keys are not copied.

Copy `backend/.env.example` to `backend/.env` for a new local setup. When an existing file is present, preserve its settings and update only the Ollama URL/model settings. Restart the backend after changing them. The frontend continues using `/api`; Ollama URLs, credentials and direct model calls remain server-side.

```cmd
cd /d E:\QueryMind
.venv\Scripts\python.exe scripts\dev.py
```

Open Settings → Service connections to verify the query model, embedding model and search service. Sample practice and manual SQL do not require model inference.

## Verify or stop

```powershell
docker compose -f docker-compose.yml -f infra/ollama-local.yml exec ollama ollama list
docker compose -f docker-compose.yml -f infra/ollama-local.yml ps ollama
docker compose -f docker-compose.yml -f infra/ollama-local.yml stop ollama
```

Stopping the container preserves its model volume. `OLLAMA_LOCAL_PORT` optionally changes the host port; keep the backend URL consistent with it. The override binds to 127.0.0.1, so it does not expose an unauthenticated Ollama endpoint to the network.

## Git and Vercel

The root `.env`, `backend/.env`, model files, databases, local reports and installed dependencies stay outside Git. Commit the Compose files, example configuration and application source.

For the current architecture, deploy the Next.js frontend to Vercel and configure its server-only `API_INTERNAL_URL` with the publicly reachable HTTPS backend origin. The API, persistent application/workspace data, Qdrant and Docker Ollama need a persistent backend host. Docker-internal names such as `ollama` work only on their Docker network; localhost on Vercel does not refer to this Windows computer. Model endpoints and credentials do not belong in `NEXT_PUBLIC_` variables.

The existing production guards still require secure cookies, Redis, a managed application database and a persistent connection-encryption key. A Git repository destination and hosted backend URL must be set before publishing a fully working remote deployment.

## Verified on 11 December 2026

- Docker Ollama 0.40.16 is healthy on `127.0.0.1:11435`, with restart policy `unless-stopped` and a persistent model volume.
- `llama3.2:3b` and `nomic-embed-text:latest` were copied from the existing model cache and verified by the model-initialization job. Their digests match the Windows installation's models.
- Real embedding requests return 768-dimensional vectors. The Docker runtime uses CPU inference on this machine.
- The complete real application workflow passed: clarification, CREATE proposal/refinement, explicit approval, INSERT, SELECT with expected rows, real Qdrant verification, ALTER, UPDATE, grouped SELECT, typed DELETE and typed DROP. Only synthetic private workspaces were used.
- An integration test exposed the model occasionally putting SQL in its message field. Complete statement-shaped responses now pass through the ordinary SQL validator and approval pipeline. Regression tests verify that malformed/prose responses, multiple statements, unauthorized tables and missing destructive confirmations remain blocked.
- 167 backend tests pass; 65 optional remote gates were not rerun for this configuration change. TypeScript, production build and Compose configuration checks pass. The normal app's readiness endpoint reports all configured services healthy through Docker Ollama.
