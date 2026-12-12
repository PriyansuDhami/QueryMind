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

If the temporary tunnel changes, update the single `API_INTERNAL_URL` record in Vercel Production/Preview and run the workflow on `main` again. Its API probe uses that newly pulled destination, so an expired address in the previous deployment does not prevent recovery.

## Backend and test limits

This automates frontend deployment. It does not update Docker on the developer's PC or keep that PC online. The demo API and its tunnel must be available for the deployment health check and for visitors. Backend changes still require rebuilding the appropriate Docker service. An always-on backend host is needed before setting up independent backend deployment.

GitHub's standard suite skips the two optional real-model browser scenarios and external-service test gates. The runners do not download model weights or connect to private local databases. Full model verification remains a separate check against isolated synthetic data with Ollama and Qdrant running. A successful health probe establishes reachability, not correctness for every model response.
