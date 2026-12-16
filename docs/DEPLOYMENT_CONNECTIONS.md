# QueryMind deployment connections

Last verified: 16 December 2026 (India time).

The frontend is deployed on Vercel. The move to Render is in preparation; the Render workspace is empty and no Neon database project has been created yet. A diagram arrow marked **planned** describes a connection that still needs implementation and verification.

## Deployment target

```mermaid
flowchart TD
    Developer[Developer] -->|Push source| GitHub[Private GitHub repository]
    GitHub --> Tests[GitHub Actions tests]
    Tests -->|Existing frontend deployment workflow| Vercel[Vercel frontend]
    Tests -.->|Planned backend deployment| Render[Render Docker API]
    Browser[User browser] -->|HTTPS| Vercel
    Vercel -.->|Planned API_INTERNAL_URL routing| Render
    Render -.->|Planned application database connection| Neon[Neon PostgreSQL]
    Render -.->|Storage implementation pending| Workspaces[Durable personal databases]
    Render -.->|Hosting pending| Redis[Redis rate limiter]
    Render -.->|Hosting pending| Qdrant[Qdrant retrieval and documents]
    Render -.->|Hosting pending| Ollama[Ollama models]
    Monitor[External health monitor] -.->|Planned GET health check| Render
```

The browser continues using same-origin `/api/*` routes. Vercel forwards these to the server-only `API_INTERNAL_URL`; database credentials never belong in browser environment variables. CORS must include the exact frontend origin and cookies remain secure.

## Verified status

| Component | Status | What remains |
| --- | --- | --- |
| GitHub | Private `PriyansuDhami/QueryMind` repository | Publish reviewed implementation changes as they become ready |
| GitHub Actions | Existing backend/browser checks and Vercel deployment workflow | Backend deployment integration and an actual end-to-end deployment run |
| Vercel | Existing frontend at `https://querymind-preview.vercel.app` | Switch its API origin only after a new backend passes verification; current API availability has not been reverified for this report |
| Render | Official CLI authenticated; user selected `My Workspace`; service listing is empty | Deployable configuration, dependencies and durable storage |
| Neon account | Connected; organisation verified on Free; official CLI sign-in completed | Create a separate QueryMind project and test migrations on an isolated branch |
| Application data | Existing local installation remains in place | Durable cloud accounts, notes, progress, history and connection metadata |
| Personal workspaces | Existing backend uses individual SQLite files | Implement and verify persistence outside Render Free's disposable filesystem |
| Redis / Qdrant / Ollama | Existing Docker configuration retained | Reachable cloud service URLs, private credentials and runtime checks |
| Health monitoring | Lightweight checker prepared locally; four tests passed | Publish the checker and configure an external monitor after the backend is ready |

Render account access and Neon account access do not mean that a backend or database has been deployed. Periodic health requests do not preserve local files. No paid plan or disposable user-data installation has been selected.

## Current local architecture

```mermaid
flowchart LR
    Web[Next.js frontend] --> API[FastAPI backend]
    API --> AppDB[Application database]
    API --> Personal[Personal SQLite workspaces]
    API --> Redis[Redis]
    API --> Qdrant[Qdrant]
    API --> Ollama[Ollama]
    API --> MCP[MCP subprocess]
```

The application database holds authentication, notes, progress, history and connection metadata. Personal database files hold the tables users create. Qdrant stores retrieval/documentation data; Ollama supplies generation and embedding models. All persistent data locations must survive restart and redeployment before the cloud installation is ready for real users.

## Agent tooling

The Neon skills and connected Neon tools are already supplied by the installed Neon integration. Project-local `neon skills status` reported no separately installed skill copies; the official setup reference says to reuse an already accessible skill, so no duplicate skill copies were installed.

The repository's [Codex configuration](../.codex/config.toml) registers `https://mcp.neon.tech/mcp` using OAuth and contains no key or password. Codex's standalone `mcp` management command reads global registrations; the new project registration was validated through an explicit configuration override. Reopen the project in a new Codex session to load the project configuration; sign in if that MCP client requests its own OAuth authorization. The already connected integration remains available in this chat.

Existing global Codex configuration, environment files and Neon CLI credentials were preserved. The fetched skill, setup reference and preservation hashes are kept locally under ignored `.tools/neon-setup`. Credentials under `.tools/neon-auth` and `.tools/render-auth` must never be committed.

## Verification before frontend cutover

1. Run application migrations against a separate database branch using a direct connection. Use a pooled connection for normal application traffic where compatible.
2. Verify login, private notes, practice progress, personal table creation, database map and SQL exports.
3. Verify the real model/retrieval/MCP paths using the configured services.
4. Restart and redeploy the candidate, then verify that saved user data remains. Test backup restoration separately.
5. Verify trusted public HTTPS and authenticated dependency readiness, then update Vercel and test its same-origin API route.
6. Enable external monitoring and backend deployment automation only after the preceding checks pass.

The local migration preparation currently passes 175 backend tests, with 65 optional integration tests skipped. This is not evidence of a successful live Neon migration, a Render deployment, or cloud durability.

See [architecture](ARCHITECTURE.md), [setup](SETUP.md) and [verification](VERIFICATION.md) for the existing implementation.
