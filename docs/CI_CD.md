# QueryMind CI/CD

The workflow is [.github/workflows/ci.yml](../.github/workflows/ci.yml). Its two test jobs run for pushes, pull requests, and manual runs. Production deployment runs only from `main`, after both jobs succeed.

1. Backend tests and Docker Compose configuration validation run on a GitHub-hosted runner.
2. A separate runner checks frontend types, builds against its local test API, and runs Chromium browser journeys with synthetic accounts.
3. The deployment job pulls the existing Vercel production configuration, checks that the configured API is reachable, builds the production frontend, and uploads the prebuilt output.
4. The job checks the live frontend and API, and adds the deployment URL and commit to the run summary.

Failed tests prevent deployment. Branches and pull requests never receive deployment credentials. Runs on the same branch are serialized; pull-request runs may be replaced by a newer run. Only the deployment job receives the three Vercel secrets. Local test artifacts are never used as the production build because their API destination differs.

## Repository settings

The repository's Actions secrets must include `VERCEL_TOKEN`, `VERCEL_ORG_ID`, and `VERCEL_PROJECT_ID`. Use a token restricted to the QueryMind project or its team where supported. Store the value directly in GitHub Secrets; do not commit it or paste it into issues, logs, or chat. Renew it in GitHub before its chosen expiry. The CLI's OAuth sign-in cannot create a personal deployment token; token creation requires the Vercel dashboard or an existing classic token.

The existing Vercel project must retain its server-only production `API_INTERNAL_URL`. The workflow uses Node 24 and Vercel CLI 69.0.0. Deployments are controlled by Actions; enabling Vercel Git auto-deploy in addition would create another deployment path outside the test gate.

## Daily use

Push changes to `main` to run checks and deploy automatically. Check progress at [GitHub Actions](https://github.com/PriyansuDhami/QueryMind/actions). To repeat checks and deployment without a code change, open **QueryMind CI/CD**, choose **Run workflow**, and select `main`.

If the hosted backend URL changes, update the server-only `API_INTERNAL_URL` record in Vercel Production/Preview and run the workflow on `main` again. Its API probe uses the newly pulled destination. The current hosted API does not depend on a PC tunnel.

## Backend and test limits

Render independently watches commits that change `backend/**` and builds the existing Docker backend. GitHub Actions runs the test gates and publishes the frontend to Vercel. These paths are independent: Render auto-deployment is not gated by the Actions test jobs. Check the Render deployment status separately after backend changes. Neon holds user data outside the temporary container filesystem. Local Docker containers are not updated by this cloud pipeline.

A healthy core API does not establish that model services are configured. Render Free can idle; this setup does not guarantee continuous availability. See [deployment connections](DEPLOYMENT_CONNECTIONS.md) for the verified components and remaining limits.

GitHub's standard suite skips the two optional real-model browser scenarios and external-service test gates. The runners do not download model weights or connect to private local databases. Full model verification remains a separate check against isolated synthetic data with Ollama and Qdrant running. A successful health probe establishes reachability, not correctness for every model response.
