# QueryMind on OCI Always Free

Prepared 14 December 2026. This is a fresh installation: do not copy or delete the existing PC databases. Follow one stage at a time and pass its verification before continuing. Commands marked **PowerShell** run on your Windows PC; commands marked **Linux** run inside your SSH session on the new VM. Replace uppercase placeholders locally; never send private keys, passwords, tokens, or `.env` contents to chat or GitHub.

**Current status:** project inspection and local configuration checks are complete. No OCI account, VM, DNS record, certificate, or cloud installation has been created or tested. These deployment files must be committed and pushed to the private repository before the VM can clone them. The existing Vercel backend URL has not been changed.

## 1. What runs where

```text
GitHub main -> automated tests -> approved deploy/oci commit
                                    |
                            OCI VM pulls commit
                                    |
Browser -> Vercel frontend -> HTTPS API hostname -> Caddy -> backend
                                                         |-- MySQL
                                                         |-- Redis
                                                         |-- Qdrant
                                                         |-- Ollama
                                                         `-- personal SQLite workspaces
```

GitHub stores source and runs CI. Docker packages the existing backend and its dependencies. Oracle supplies the Linux computer that keeps those containers running when your PC is off. Vercel continues serving the frontend and forwarding `/api/*` requests to Oracle. No frontend container is needed on Oracle.

The inspected backend is Python/FastAPI with Alembic migrations, rather than an assumed framework. Its production configuration requires MySQL, Redis, secure cookies and a persistent connection-encryption key. Personal SQLite workspaces remain supported. Llama, embeddings, RAG and MCP are retained; MCP runs inside the backend as a subprocess.

| Existing file | Purpose |
| --- | --- |
| `backend/Dockerfile` | Existing backend image, non-root application UID 10001 |
| `docker-compose.yml` | Existing full local stack; left intact |
| `infra/backend-local.yml` | Existing local/demo overrides; left intact |
| `infra/mysql/01-init.sh` | Existing application/query database initialization |
| `backend/app/config.py` | Actual environment settings and production safeguards |
| `frontend/next.config.ts` | Existing same-origin API forwarding configuration |
| `infra/oci/compose.yml` | Separate deployment of the existing containers for OCI |
| `scripts/oci/` | Private configuration generation, verification, backups and deployment |
| `.github/workflows/ci.yml` | Existing tests/Vercel workflow plus optional OCI promotion |

| Service | Purpose | Host exposure |
| --- | --- | --- |
| Caddy | Trusted HTTPS and reverse proxy | TCP 80/443 |
| Backend | Authentication, SQL, notes, practice, schema tools, assistant | `127.0.0.1:8100` only |
| MySQL | Application accounts/notes/progress and shared commerce query schema | Docker network only |
| Redis | Shared rate-limit/cache state | Docker network only |
| Qdrant | Search vectors and uploaded schema documentation | Docker network only |
| Ollama | Llama and embedding models | Docker network only |

No managed database, Kubernetes, NAT gateway, load balancer or paid model API is required. External databases that a user connects to must separately allow the VM to reach them. A database listening only on that user's laptop is not reachable through `localhost` on the VM. Do not expose laptop databases to the internet just to make a connection work.

## 2. Free-tier limits and account setup — your next stage

Oracle currently lists A1 allowance as **1,500 OCPU-hours and 9,000 GB-hours/month: 2 OCPUs and 12 GB RAM**. Older 4-core/24-GB tutorials do not match the current documentation. The tenancy has **200 GB combined boot/block storage and five volume backups**, in its home region. AMD micro instances have 1 GB RAM and are unsuitable for this complete stack. Capacity can be unavailable; try another availability domain within the home region or wait. [Oracle Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

1. Open [Oracle signup](https://signup.cloud.oracle.com/). Use accurate identity/contact information and a payment card you are authorized to use. Complete verification privately on Oracle's site. Enable MFA.
2. Choose the home region carefully: it cannot be changed after provisioning. Prefer an appropriate nearby region, after checking A1 availability where possible. [Oracle region guidance](https://docs.oracle.com/en-us/iaas/Content/Identity/regions/managingregions.htm)
3. Stay on the free account. Do not upgrade to Pay As You Go for this zero-cost plan. Trial credit is temporary and does not prove a resource is Always Free. Card verification can involve a temporary authorization hold. [Oracle Free Tier FAQ](https://www.oracle.com/cloud/free/faq/)
4. In Billing, inspect Cost Analysis and Limits/Usage. Add a small budget alert, but understand that budgets are **alerts, not spending caps**. Use compartment quotas where available. [Oracle budgets](https://docs.oracle.com/en-us/iaas/Content/Billing/Concepts/budgetsoverview.htm)

**Gate:** sign-in and MFA work, the home region is confirmed, and the account's actual free allocation is visible. Do not create a resource whose eligibility or price is unclear. No payment, identity or verification details need to be shared with anyone helping with deployment.

## 3. Create SSH access and the VM

**PowerShell — generate a dedicated SSH key.** First check for an existing file; reuse it if appropriate rather than overwrite it. The private file stays on your PC. Only the `.pub` file goes into Oracle. Use a passphrase when prompted.

```powershell
$ociKey = Join-Path $env:USERPROFILE '.ssh\querymind-oci'
Test-Path $ociKey
# Run the next command only when the preceding result is False:
ssh-keygen -t ed25519 -f $ociKey -C 'querymind-oci-admin'
Get-Content "$ociKey.pub"
```

In OCI Compute > Instances > Create, review these settings **before clicking Create**, since selecting paid resources can incur charges:

| Setting | Choice |
| --- | --- |
| Region | Your home region |
| Name | `querymind` |
| Image | Always Free eligible Ubuntu 24.04, ARM/AArch64 |
| Shape | `VM.Standard.A1.Flex`, 2 OCPU, 12 GB RAM, within remaining free allocation |
| Boot volume | 100 GB if confirmed within the free allocation; default eligible performance, no paid auto-tuning |
| Network | Public subnet with internet gateway and `0.0.0.0/0` internet route |
| Public IP | One VM public IPv4; check current pricing/eligibility in your tenancy |
| SSH | Paste your dedicated public key |
| Extras | No paid image, GPU, NAT gateway, load balancer or additional paid services |

If A1 capacity is unavailable, stop and wait or try another permitted availability domain. Do not substitute a paid shape. Check the volume size actually visible inside Linux before assuming the full requested space is usable.

Configure an attached NSG or security list with stateful IPv4 ingress:

| Source | TCP port | Reason |
| --- | --- | --- |
| Your current public IPv4 followed by `/32` | 22 | Your SSH access |
| `0.0.0.0/0` | 80 | HTTPS certificate issuance and redirect |
| `0.0.0.0/0` | 443 | Public API |

Keep required platform/ICMP/storage rules and normal outbound access. All attached NSGs/security lists combine their permissions: after adding your `/32`, remove any **broad TCP 22 allowance** elsewhere. Keep your first SSH session open and test a second before tightening rules. If your home IP changes, update the `/32`. Do not open MySQL, Redis, Qdrant, Ollama, Caddy admin, or port 8100 publicly. This guide uses IPv4; do not add an AAAA record or IPv6 ingress without separately securing it.

**PowerShell — connect to the new VM.** Replace the placeholder with its actual address. Verify the server's SSH host fingerprint through an independent trusted OCI console/serial-console path before accepting it; do not disable host-key checking.

```powershell
$ociPublicIp = 'YOUR_VM_PUBLIC_IPV4'
ssh -i $ociKey "ubuntu@$ociPublicIp"
```

**Linux — verify architecture, memory, storage and image.** These are read-only checks.

```bash
uname -m
cat /etc/os-release
free -h
df -h /
```

**Gate:** `aarch64`, Ubuntu 24.04, approximately 12 GB memory, adequate usable root storage, and a second SSH connection succeeds. Recheck the OCI cost estimate and allocation.

## 4. Install Docker and prepare persistent storage

**Linux, as `ubuntu` — install Docker from its official Ubuntu repository.** This installs Docker Engine and the Compose plugin, without changing the application. These commands assume the fresh Ubuntu VM selected above. [Docker installation](https://docs.docker.com/engine/install/ubuntu/)

```bash
sudo apt update
sudo apt install -y ca-certificates curl git python3 iptables
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
sudo tee /etc/apt/sources.list.d/docker.sources >/dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
sudo docker run --rm hello-world
sudo docker compose version
```

Create a dedicated trusted deployment user and private directories. Docker-group membership is effectively root access; give it only to this trusted administrator, never to app users. [Docker permissions](https://docs.docker.com/engine/install/linux-postinstall/)

```bash
sudo adduser --disabled-password --gecos '' querymind
sudo usermod -aG docker querymind
sudo install -d -o querymind -g querymind -m 0750 /srv/querymind
sudo install -d -o querymind -g querymind -m 0700 /srv/querymind/config /srv/querymind/state /srv/querymind/backups
sudo install -d -o querymind -g querymind -m 0750 /srv/querymind/releases /srv/querymind/data
sudo install -d -o querymind -g querymind -m 0755 /srv/querymind/public
sudo install -d -o 10001 -g 10001 -m 0700 /srv/querymind/data/application
sudo install -d -o querymind -g querymind -m 0700 /home/querymind/.ssh
sudo install -o querymind -g querymind -m 0600 /home/ubuntu/.ssh/authorized_keys /home/querymind/.ssh/authorized_keys
sudo -iu querymind
docker info --format '{{.Architecture}}'
```

The last commands authorize the same **public** admin key for the deployment user and start a fresh login with Docker permissions. No private admin key is copied onto the VM. Named Docker volumes hold MySQL, Redis, Qdrant, models and certificates; `/srv/querymind/data/application` holds personal workspaces. Both live on the persistent boot disk. Instance deletion with boot-volume deletion would lose them; a VM disk is not a backup.

**Gate:** Docker reports an ARM architecture without permission errors. Keep the original `ubuntu` SSH session available for administrative commands.

## 5. Give the server read-only repository access

**Linux, as `querymind` — create a repository-specific deploy key.** Leave its passphrase empty because the systemd deployment timer must read the private repository unattended. This private key remains on the VM, is restricted to this repository and must have **no write access**.

```bash
ssh-keygen -t ed25519 -f /home/querymind/.ssh/github-readonly -N '' -C 'querymind-oci-readonly'
cat /home/querymind/.ssh/github-readonly.pub
```

Add the printed **public** key under GitHub > PriyansuDhami/QueryMind > Settings > Deploy keys. Leave **Allow write access unchecked**. Never print or copy the private key.

Populate GitHub host keys from GitHub's HTTPS API, rather than disabling SSH checks or blindly accepting `ssh-keyscan` output. Stop if HTTPS verification fails.

```bash
python3 - <<'PY'
import json, os, urllib.request
from pathlib import Path
request = urllib.request.Request('https://api.github.com/meta', headers={'User-Agent': 'QueryMind-setup'})
with urllib.request.urlopen(request, timeout=20) as response:
    keys = json.load(response)['ssh_keys']
target = Path.home() / '.ssh' / 'known_hosts'
with target.open('a') as handle:
    for key in keys:
        if key.startswith('ssh-ed25519 '):
            handle.write('github.com ' + key + '\n')
os.chmod(target, 0o600)
PY
export GIT_SSH_COMMAND='ssh -i /home/querymind/.ssh/github-readonly -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes'
git clone git@github.com:PriyansuDhami/QueryMind.git /srv/querymind/repo
git -C /srv/querymind/repo config core.sshCommand "$GIT_SSH_COMMAND"
cd /srv/querymind/repo
test -f infra/oci/compose.yml
```

**Gate:** the private clone succeeds and contains the OCI files. If they are absent, publish the reviewed deployment changes first; do not substitute a different stack.

## 6. Create a free hostname and private environment

Create an available hostname at [DuckDNS](https://www.duckdns.org/). Point its IPv4 address to the VM's public IP. DuckDNS provides free DNS; no domain purchase is required. Its account/token stays private. Update the record if the VM's public address changes. [DuckDNS service](https://www.duckdns.org/about.jsp)

**PowerShell — confirm public DNS.** The result must match the VM address before certificate setup.

```powershell
Resolve-DnsName 'YOUR_HOST.duckdns.org' -Type A
```

**Linux, as `querymind` — generate the private production configuration.** Substitute the hostname and your certificate contact email. The generator creates independent random passwords and a persistent Fernet encryption key, writes mode 0600 outside the repository, and refuses to overwrite an existing file. Do not `cat` this file, commit it or paste it into chat.

```bash
cd /srv/querymind/repo
python3 scripts/oci/configure.py \
  --api-host YOUR_HOST.duckdns.org \
  --frontend-origin https://querymind-preview.vercel.app \
  --acme-email YOUR_EMAIL
stat -c '%a %U %n' /srv/querymind/config/.env
```

| Setting | Configuration |
| --- | --- |
| MySQL root/app/query passwords | Generated independently, kept on VM |
| `CONNECTION_ENCRYPTION_KEY` | Generated once; back up privately and retain across releases |
| `ENVIRONMENT`, `COOKIE_SECURE` | Production and true, supplied by cloud Compose |
| `PUBLIC_ORIGIN` -> `CORS_ORIGINS` | Exact canonical Vercel HTTPS origin |
| Application/query DSNs | Built from generated passwords and private MySQL service |
| `REDIS_URL`, `QDRANT_URL`, `OLLAMA_URL` | Private Compose service addresses |
| Model names | Existing `llama3.2:3b` and `nomic-embed-text` |
| `REGISTRATION_ENABLED` | False initially; explicitly provision installation members |
| Data and public status paths | Fixed `/srv/querymind/data` and `/srv/querymind/public` |

**Gate:** permissions show `600 querymind`; DNS resolves correctly. Preserve the environment file. Changing database passwords there alone does not rotate credentials inside an already initialized MySQL volume.

## 7. Bootstrap the containers

**Linux, as `ubuntu` in a separate session — install the minimal HTTP/HTTPS host rules.** OCI also has its own network firewall. Do **not enable UFW or flush iptables**: Oracle documents an Ubuntu issue where that can remove essential storage rules and break reboot. This unit adds only TCP 80/443 and leaves existing rules in place. [Oracle Ubuntu firewall issue](https://docs.oracle.com/en-us/iaas/Content/Compute/known-issues.htm)

```bash
sudo install -m 0644 /srv/querymind/repo/infra/oci/querymind-ingress.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now querymind-ingress.service
sudo systemctl status querymind-ingress.service --no-pager
sudo install -d -m 0755 /opt/querymind/bin
sudo install -m 0755 /srv/querymind/repo/scripts/oci/deploy.sh /opt/querymind/bin/deploy.sh
```

**Linux, as `querymind` — validate configuration, build on ARM, start private dependencies, and download both models.** No existing volume is deleted. Downloads and the initial build can take time; keep the session open.

```bash
cd /srv/querymind/repo
export QM_RELEASE="$(git rev-parse HEAD)"
dc() { docker compose -p querymind-oci --env-file /srv/querymind/config/.env -f /srv/querymind/repo/infra/oci/compose.yml "$@"; }
dc config --quiet
dc build backend
dc up -d --wait --wait-timeout 240 mysql redis qdrant ollama
dc run --rm --no-deps model-init
dc exec ollama ollama list
/opt/querymind/bin/deploy.sh --revision "$QM_RELEASE"
```

The deployment script uses immutable release directories, runs existing Alembic migrations, starts the API, and verifies MySQL, query schema, Redis, Qdrant and model availability. Image manifests support ARM; this actual VM build is still required to verify all pinned Python packages and runtime behavior. Inspect build failures rather than silently changing dependency versions.

Start Caddy only after validating its configuration. It obtains and renews trusted certificates automatically when DNS and TCP 80/443 are reachable. A raw IP with a locally trusted certificate is unsuitable for Vercel. [Caddy HTTPS](https://caddyserver.com/docs/automatic-https)

```bash
dc run --rm --no-deps --entrypoint caddy proxy validate --config /etc/caddy/Caddyfile
dc up -d --no-deps --wait --wait-timeout 180 proxy
dc ps
curl --fail --silent --show-error http://127.0.0.1:8100/api/health/live
```

If a check fails, inspect `dc logs --tail 100 SERVICE` privately. Logs can contain operational/user information: redact before sharing. Do not advance just because a container says `running`.

**PowerShell — verify real public HTTPS without skipping certificate checks.** Then confirm private service ports are closed from outside; repeat the port test for 3306, 6379, 6333, 11434, 8100 and 2019.

```powershell
$ociApi = 'https://YOUR_HOST.duckdns.org'
Invoke-RestMethod "$ociApi/api/health/live"
Invoke-RestMethod "$ociApi/deployment-status"
Test-NetConnection $ociPublicIp -Port 443
Test-NetConnection $ociPublicIp -Port 3306
```

**Gate:** dependency verification passes, public health returns success with a trusted certificate, status contains the deployed commit, and private ports are unreachable. If certificate issuance fails, check DNS, both firewall layers and Caddy logs; do not repeatedly recreate certificates/volumes.

## 8. Provision your owner and verify authenticated readiness

**Linux, as `querymind` — create the first member using the existing management command.** It prompts securely for the display name and a 12+ character password. The name you enter is the real display name shown by the application. Passwords do not belong in command arguments.

```bash
dc exec backend python -m app.manage create-user YOUR_EMAIL
```

**PowerShell — authenticate privately and check dependency readiness.** `Get-Credential` prompts locally; enter the account email as its username. No session cookie, response headers or password is printed. The readiness endpoint requires authentication and can return HTTP 200 with `ready: false`, so check the actual field.

```powershell
$ociCredential = Get-Credential -Message 'QueryMind cloud account: enter email and password'
$ociLoginBody = @{ email = $ociCredential.UserName; password = $ociCredential.GetNetworkCredential().Password } | ConvertTo-Json
try {
    $null = Invoke-RestMethod "$ociApi/api/auth/login" -Method Post -ContentType 'application/json' -Body $ociLoginBody -SessionVariable ociSession
    $ociReady = Invoke-RestMethod "$ociApi/api/health/ready" -WebSession $ociSession
    if (-not $ociReady.ready) { throw 'Cloud dependency readiness failed; inspect the VM before continuing.' }
    'Authenticated cloud readiness passed.'
} finally {
    Remove-Variable ociLoginBody, ociCredential, ociSession, ociReady -ErrorAction SilentlyContinue
}
```

Do not run `app.smoke` by bypassing its production safeguard. Provision additional authorized members with the same CLI. Public registration remains disabled until you deliberately choose to allow it and review exposure/rate limits.

**Gate:** the owner can authenticate and readiness is true. Downloaded models are not proof of acceptable inference speed: benchmark real assistant requests in the next stage.

## 9. Connect Vercel and verify the complete application

In the existing Vercel project's **Production** environment variables, record the old `API_INTERNAL_URL` privately for rollback and set it to `https://YOUR_HOST.duckdns.org`. This is a **server-only** setting. The current frontend forwards same-origin `/api/*`; do not add a public browser API variable or change cookie authentication to cross-site mode.

Redeploy the current tested frontend using its existing GitHub Actions workflow. The rewrite is generated at build time, so changing an environment variable alone does not update an existing deployment. Keep the exact Vercel origin in the backend CORS allowlist; no wildcard or insecure cookie change is needed. Preview origins require deliberate allowlisting if you later want them.

**PowerShell — confirm the Vercel route reaches the remote API.** Then test the UI in a browser with the new owner account.

```powershell
Invoke-RestMethod 'https://querymind-preview.vercel.app/api/health/live'
```

| Feature | Required check |
| --- | --- |
| Account | Login/logout/relogin; actual name appears; secure session persists |
| SQL workspace | Read shared commerce data; run SQL in a personal workspace |
| Table designer/database map | Create a personal table, verify only allowed schema appears, export SQL and import into a separate local test DB |
| Notes/study/practice | Save/reload a note, open study material, submit practice and retain progress |
| Assistant | Real SQL generation and response, not just model listing |
| RAG/MCP | Upload/index small documentation, retrieve it and exercise the assistant's existing tools |
| Responsive UI | Mobile and desktop; light/dark themes and keyboard navigation |
| Persistence | Recreate only the backend container and confirm the above data remains |

A1 has no GPU. CPU Llama inference may be slow with the existing context/output settings. Vercel external rewrites have a **120-second proxy timeout**; test cold and warm assistant requests through Vercel before declaring the migration ready. Raising Caddy's timeout does not raise Vercel's limit. If inference fails this gate, pause cutover and measure resource use/model latency before choosing a compatible configuration. No paid service or model replacement is silently introduced. [Vercel limits](https://vercel.com/docs/limits#proxied-request-timeout)

The backend currently does not trust forwarded client IP headers. Its production rate limits therefore aggregate users behind the proxy. Keep the conservative defaults and review real multi-user load before a larger launch; do not trust arbitrary forwarded headers or copy the much higher browser-test limits into production.

**Gate:** authenticated browser workflows and real model calls pass through Vercel. If they fail, restore the previous environment value and redeploy only if that previous backend is still online. Fresh-cloud accounts/data are separate from the old installation.

## 10. Automatic future deployments

The prepared workflow keeps existing CI and Vercel deployment behavior while OCI is disabled. After all preceding gates pass:

1. Under GitHub repository Settings > Secrets and variables > Actions > **Variables**, set `OCI_API_URL` to the verified HTTPS origin, then `OCI_DEPLOY_ENABLED` to `true`. These are non-secret configuration, not OCI credentials.
2. Allow this trusted repository's Actions workflow to update the `deploy/oci` branch. Existing rulesets may need a narrow exception for that deployment branch. Do not weaken protection for `main`.
3. Install the deployment timer below. It uses the VM's read-only repository key. GitHub needs neither a VM private SSH key nor an OCI API key. Do not run a privileged self-hosted Actions runner on the application VM.

**Linux, as `ubuntu` — install root-owned deployment units and enable polling.** The timer checks the CI-approved branch about once a minute; it builds only when a new approved commit appears.

```bash
sudo install -m 0644 /srv/querymind/repo/infra/oci/querymind-deploy.service /etc/systemd/system/
sudo install -m 0644 /srv/querymind/repo/infra/oci/querymind-deploy.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now querymind-deploy.timer
sudo systemctl list-timers querymind-deploy.timer
```

Push a small reviewed change to `main` or manually run the existing workflow on `main`. Tests must pass before CI promotes its exact commit to `deploy/oci`. The VM fetches that branch, builds the candidate while the old API runs, then briefly stops **only the API** to make consistent backups, migrate and replace it. CI verifies the published revision and public health before deploying the frontend. A deployment failure blocks the new frontend release.

This single-VM procedure has a **brief maintenance window**, including backup time; it does not promise zero downtime. MySQL, models and other dependencies keep running. On API failure the script attempts to restore the previous API image without deleting or downgrading data. A failed deployment is a failure even if the old image recovers.

Migration-file changes deliberately block automatic deployment after the first installation. Review backup/restore and compatibility, schedule maintenance, then use the full approved SHA with `--allow-migrations`. This flag permits schema changes and can make an older API incompatible; it is not a safe automatic rollback mechanism. Infrastructure, dependency-image, environment, proxy and deploy-script changes also require manual review/application. The timer does not automatically upgrade those services or its root-owned script.

**Linux — inspect the deployment outcome.** These commands do not modify data.

```bash
sudo journalctl -u querymind-deploy.service -n 100 --no-pager
cat /srv/querymind/state/active-revision
curl --fail --silent --show-error https://YOUR_HOST.duckdns.org/deployment-status
```

The CI confirmation window is ten minutes. A slow first ARM build may exceed it even if the VM later succeeds. Inspect the journal and rerun verification for the same commit; do not assume a timeout means the VM did nothing. Never log environment files to debug CI. Keep private GitHub Actions usage inside its included allowance and disable paid overage for a zero-cost budget.

**Gate:** a real test push is deployed to OCI at the expected SHA, then the frontend deploys and browser checks pass. Branch protection and actual GitHub permissions must be tested, not assumed from workflow syntax alone.

## 11. Reboot, monitoring and recovery

Docker is enabled at boot and long-running containers use `restart: unless-stopped`. A deliberately stopped container remains stopped. Health checks mark failures; Docker does **not** automatically restart a merely unhealthy container. The timer's same-revision check reports API liveness but is not a full automatic repair system.

During a planned short interruption, reboot once to prove recovery. **This disconnects SSH and temporarily interrupts the API.** Reconnect from PowerShell using the same SSH command, then check services, HTTPS, authenticated readiness and your saved note/table/progress.

```bash
sudo reboot
```

**Linux — read-only troubleshooting after reconnecting.** Use the active revision's Compose file for accurate runtime diagnostics, rather than an outdated bootstrap checkout.

```bash
sudo systemctl is-active docker
sudo systemctl status querymind-ingress.service --no-pager
sudo systemctl list-timers querymind-deploy.timer
sudo -iu querymind
export QM_RELEASE="$(cat /srv/querymind/state/active-revision)"
dc() { docker compose -p querymind-oci --env-file /srv/querymind/config/.env -f "/srv/querymind/releases/$QM_RELEASE/infra/oci/compose.yml" "$@"; }
dc ps
dc logs --tail 100 backend
docker stats --no-stream
df -h /
docker system df
```

Identify the failing dependency and cause before restarting only that service. For example, `dc restart backend` interrupts active API requests; it preserves volumes. Out-of-memory failures require checking model/RAM usage, not repeated blind restarts. If a whole VM is unavailable, inspect OCI instance status and capacity before changing the frontend URL.

Use OCI metrics/notifications for real availability and resource monitoring; verify any chosen monitoring feature remains within included usage. Check disk growth, certificates, GitHub workflow results and Cost Analysis. Logs are rotated, but backups, images and release worktrees still accumulate. Review retention manually and copy verified backups off the VM before removing obsolete artifacts. Do not run broad Docker prune or volume-deletion commands.

Oracle may reclaim idle instances when CPU 95th percentile, network and A1 memory remain below its 20% thresholds over seven days. Free service has no SLA. Do not generate artificial load to evade reclamation; pings cannot guarantee retention. Maintain off-VM backups and a recovery plan. [Oracle idle policy](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), [free-tier availability terms](https://www.oracle.com/cloud/free/faq/)

## 12. Backups and safe restoration

Every update after the initial deployment saves a private directory under `/srv/querymind/backups` containing:

- Consistent MySQL dumps of both application and shared query databases.
- SQLite backup-API snapshots of personal workspace databases, with integrity checks.
- A full Qdrant snapshot and SHA-256 checksum, covering search/documentation data.
- The server environment file, including the encryption key needed to recover saved connections.

The Qdrant helper deletes only its temporary server-side snapshot **after** downloading/verifying it; live collections are retained. [Qdrant storage snapshot API](https://api.qdrant.tech/api-reference/snapshots/create-full-snapshot)

Backups are sensitive. The initial installation has no previous data to back up. Update-triggered backups are not a daily backup schedule; establish regular protected backups before collecting valuable user data. OCI boot-volume backups are another option only after confirming free backup/storage capacity. Download copies to a protected PC directory; never put them in Git. Models can be downloaded again, Redis holds transient service state, and certificates can be reissued, so those are excluded from these logical backups.

**PowerShell — download one chosen backup directory over SSH.** Replace the exact directory name after listing it privately on the VM. This reads server data and writes a local backup; it does not delete either copy. Keep this folder out of synchronized/public/Git directories and use encrypted local storage.

```powershell
$ociBackupDirectory = Join-Path $env:USERPROFILE 'QueryMind-private-backups'
New-Item -ItemType Directory -Force -Path $ociBackupDirectory | Out-Null
scp -i $ociKey -r "querymind@${ociPublicIp}:/srv/querymind/backups/EXACT_BACKUP_DIRECTORY" $ociBackupDirectory
```

Restoration can overwrite data and must be performed as a separate reviewed maintenance operation. Restore first into **isolated fresh volumes/workspace paths**, using the matching release/schema, backed-up environment key and the same Qdrant version. Validate the SQL dump, SQLite integrity and snapshot checksum, then test login/notes/tables/search before switching traffic. Do not import a dump over the live database, delete volumes, run `compose down -v`, or automatically downgrade migrations. Recovery is not proven until an isolated restore has actually been tested.

## Verification record

| Check | Status before OCI signup |
| --- | --- |
| Existing Docker/application/auth configuration inspected | Complete |
| Referenced container image ARM64 manifests | Confirmed; actual ARM build still pending |
| Secret generation/refusal-to-overwrite tests | Local automated checks |
| Compose, shell and GitHub workflow syntax | Local static checks |
| OCI allocation/capacity and network rules | Pending account/VM |
| Actual ARM build, migrations and dependency readiness | Pending VM |
| Public DNS, HTTPS and external private-port checks | Pending VM/hostname |
| Vercel authenticated workflows and model timing | Pending verified backend |
| GitHub promotion, VM timer, reboot and isolated restore | Pending deployment |

The target is zero hosting cost within the actual free allowance, not a guarantee of permanent capacity, no maintenance, unlimited usage or SLA-backed uptime. Recheck the linked policies and console eligibility at each provisioning stage.
