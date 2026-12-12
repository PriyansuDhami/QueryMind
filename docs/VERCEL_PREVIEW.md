# Temporary Vercel preview

This setup uses Vercel for the frontend and Docker Desktop for the API, Ollama, Redis, and Qdrant. It is a temporary testing setup: the backend becomes unavailable when the PC, Docker, or tunnel stops. A Quick Tunnel gets a new hostname when restarted, so the frontend must be rebuilt against that new origin.

## Separate demo data

Use `preview-api`, not the local `backend` service, for the public tunnel. The preview has a separate named volume, fresh application database, sample Commerce database, and its own credential-vault key. Existing local accounts, notes, history, progress, and private connections are not mounted or copied. Register a separate demo account when testing online.

```powershell
python scripts/start_docker_backend.py
docker compose -f docker-compose.yml -f infra/ollama-local.yml -f infra/backend-local.yml --profile preview up -d --wait preview-api
docker run -d --name querymind-preview-tunnel --network querymind_default cloudflare/cloudflared:2026.12.0 tunnel --no-autoupdate --url http://preview-api:8000
docker logs querymind-preview-tunnel
```

The printed HTTPS `trycloudflare.com` origin is the API destination. The tunnel points only at the isolated demo API. API authentication, SQL approval, permissions, and rate limits remain enforced. Do not point it at port 8000 or the local application's data mount.

## Vercel configuration

- Authenticate with the official Vercel CLI or connected deployment tools.
- Verify the intended personal team, project, source commit, and preview environment.
- Vercel assigns a new project's first deployment to its Production target. Obtain approval before that first publish, even for this separate demo project; later deployments can use Preview.
- Select `frontend` as the project root, Next.js as the framework, and Node 24.
- Set server-only `API_INTERNAL_URL` to the tunnel's HTTPS origin for the build. Rebuild after it changes.
- Maintain one `API_INTERNAL_URL` record covering Production and Preview. Update that record when the tunnel changes rather than adding overlapping records; a stale production-only duplicate can make the build select an expired hostname. Verify the effective production value before deploying.
- Do not upload local `.env`, `.vercel` credentials, test traces, database files, or model weights.
- After the deployment origin is assigned, set `PREVIEW_ORIGIN` to that exact origin and update `preview-api` with the same Compose files/profile. This configures CORS and same-origin mutation checks; avoid wildcard origins.

The preview API always sets secure cookies. The local API keeps its own local cookie and CORS settings. The browser calls `/api` on the Vercel origin; the frontend proxies to the tunnel.

Before sharing, check registration/login, session refresh, optional chapter notes, practice grading, schema inspection, and a reviewed SQL query through the Vercel URL. Test actual inference separately if exposing the model-assisted workflow. Do not describe the frontend alone as a complete deployed application before these checks pass.

## Stop

```powershell
docker stop querymind-preview-tunnel
docker compose -f docker-compose.yml -f infra/ollama-local.yml -f infra/backend-local.yml --profile preview stop preview-api
```

Stopping preserves the demo volume. The local app and its data remain independent. Do not delete volumes as a normal stop operation. CLI authentication and generated deployment state remain in ignored local directories, not Git.
