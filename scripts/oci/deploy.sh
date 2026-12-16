#!/usr/bin/env bash
# Linux only. Root-owned copy installed at /opt/querymind/bin/deploy.sh.
# No volume deletion, image pruning, git reset, or infrastructure replacement.
set -Eeuo pipefail
umask 077

root=/srv/querymind
repo="$root/repo"
env_file="$root/config/.env"
state="$root/state/active-revision"
revision=''
allow_migrations=false
while (($#)); do
  case "$1" in
    --revision) revision="${2:?Supply a full commit SHA}"; shift 2 ;;
    --allow-migrations) allow_migrations=true; shift ;;
    *) echo 'Usage: deploy.sh [--revision FULL_SHA] [--allow-migrations]' >&2; exit 2 ;;
  esac
done
[[ -f "$env_file" && -d "$repo/.git" ]] || { echo 'Complete the server bootstrap first.' >&2; exit 1; }
mkdir -p "$root/state" "$root/releases" "$root/backups" "$root/public"
exec 9>"$root/state/deploy.lock"
flock -n 9 || { echo 'Another deployment is running.'; exit 0; }
if [[ -z "$revision" ]]; then
  if ! git -C "$repo" ls-remote --exit-code origin refs/heads/deploy/oci >/dev/null; then
    echo 'No approved deploy/oci branch yet; waiting for CI.'
    exit 0
  fi
  git -C "$repo" fetch --no-tags origin +refs/heads/deploy/oci:refs/remotes/origin/deploy/oci
  revision="$(git -C "$repo" rev-parse refs/remotes/origin/deploy/oci^{commit})"
fi
[[ "$revision" =~ ^[0-9a-f]{40}$ ]] || { echo 'A full, lowercase commit SHA is required.' >&2; exit 1; }
git -C "$repo" cat-file -e "$revision^{commit}"
old=''
[[ ! -f "$state" ]] || old="$(cat "$state")"
[[ -z "$old" || "$old" =~ ^[0-9a-f]{40}$ ]] || { echo 'The active revision record is invalid; inspect it before deploying.' >&2; exit 1; }
if [[ "$old" == "$revision" ]]; then
  curl --fail --silent --show-error --max-time 10 http://127.0.0.1:8100/api/health/live >/dev/null
  echo 'The approved revision is already active and responding.'
  exit 0
fi
if [[ -n "$old" ]] && ! "$allow_migrations" && [[ -n "$(git -C "$repo" diff --name-only "$old" "$revision" -- backend/migrations)" ]]; then
  echo 'Migration files changed. Review backups and a maintenance plan, then deploy manually with --allow-migrations.' >&2
  exit 1
fi
release="$root/releases/$revision"
if [[ ! -d "$release" ]]; then
  git -C "$repo" worktree add --detach "$release" "$revision"
fi
[[ "$(git -C "$release" rev-parse HEAD)" == "$revision" ]] || { echo 'Release checkout does not match the requested revision.' >&2; exit 1; }
git -C "$release" diff --quiet
git -C "$release" diff --cached --quiet

# These fixed paths ensure the backups match the actual persistent application data.
python3 - "$env_file" <<'PY'
import sys
from pathlib import Path
values = dict(line.split('=', 1) for line in Path(sys.argv[1]).read_text().splitlines() if line and not line.startswith('#'))
if values.get('QM_DATA_DIR') != '/srv/querymind/data' or values.get('QM_PUBLIC_DIR') != '/srv/querymind/public':
    raise SystemExit('Unexpected data/status paths; review the server configuration before deployment.')
PY

compose() {
  QM_RELEASE="$revision" docker compose -p querymind-oci --env-file "$env_file" -f "$release/infra/oci/compose.yml" "$@"
}
compose config --quiet
# The old API continues running during the candidate build.
compose build backend
changed=false
restore_api() {
  result=$?
  trap - ERR
  if "$changed" && [[ -n "$old" ]]; then
    echo 'Candidate failed; attempting to restore the previous API image. Databases are not downgraded.' >&2
    QM_RELEASE="$old" docker compose -p querymind-oci --env-file "$env_file" -f "$root/releases/$old/infra/oci/compose.yml" up -d --no-deps --wait --wait-timeout 120 backend || true
  fi
  exit "$result"
}
trap restore_api ERR
if [[ -n "$old" ]]; then
  echo 'Entering the brief API maintenance window for consistent backups and replacement.'
  compose stop -t 40 backend
  changed=true
  backup="$root/backups/$(date -u +%Y%m%dT%H%M%SZ)-$old"
  mkdir -m 700 "$backup"
  compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysqldump -uroot --single-transaction --no-tablespaces --databases querymind_app commerce' | gzip >"$backup/databases.sql.gz"
  cp "$env_file" "$backup/server.env"
  docker run --rm -i --network none --user 0 \
    -e BACKUP_OWNER_UID="$(id -u)" -e BACKUP_OWNER_GID="$(id -g)" \
    -v "$root/data/application:/source:ro" -v "$backup:/backup" \
    --entrypoint python "querymind-oci-backend:$revision" - <"$release/scripts/oci/snapshot_workspaces.py"
  compose run --rm --no-deps -T --user 0 \
    -e BACKUP_OWNER_UID="$(id -u)" -e BACKUP_OWNER_GID="$(id -g)" \
    -v "$backup:/backup" --entrypoint python migrate - <"$release/scripts/oci/backup_search.py"
fi
compose run --rm --no-deps migrate
changed=true
compose up -d --no-deps --wait --wait-timeout 180 backend
compose exec -T backend python - <"$release/scripts/oci/verify_services.py"
curl --fail --silent --show-error --max-time 10 http://127.0.0.1:8100/api/health/live >/dev/null
python3 - "$root/public" "$root/state" "$revision" <<'PY'
import json, os, sys
from pathlib import Path
public, state, revision = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
pending = public / 'release.json.tmp'
pending.write_text(json.dumps({'revision': revision, 'status': 'ready'}) + '\n')
pending.chmod(0o644)
os.replace(pending, public / 'release.json')
pending = state / 'active-revision.tmp'
pending.write_text(revision + '\n')
os.replace(pending, state / 'active-revision')
PY
trap - ERR
echo "Backend revision is healthy: $revision"
echo 'No data volumes or previous release images were deleted.'
