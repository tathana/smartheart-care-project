#!/usr/bin/env bash
set -euo pipefail
umask 077

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(cd "$BACKEND_DIR/.." && pwd)"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_ROOT="${HOME}/smartheart-backups/predeploy-${STAMP}"

mkdir -p "$BACKUP_ROOT/config"
docker exec smartheart_db_prod pg_dump -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}" -Fc > "$BACKUP_ROOT/smartheart.dump"
cp "$BACKEND_DIR/docker-compose.prod.yml" "$BACKUP_ROOT/config/"
cp "$BACKEND_DIR/nginx.conf" "$BACKUP_ROOT/config/"
cp "$BACKEND_DIR/.env" "$BACKUP_ROOT/config/backend.env"
git -C "$REPO_DIR" rev-parse HEAD > "$BACKUP_ROOT/config/deployed-commit.txt"
docker ps --no-trunc > "$BACKUP_ROOT/config/docker-ps.txt"
docker inspect smartheart_db_prod smartheart_api_prod smartheart_nginx > "$BACKUP_ROOT/config/docker-inspect.json"
sha256sum "$BACKUP_ROOT/smartheart.dump" "$BACKUP_ROOT"/config/* > "$BACKUP_ROOT/checksums.sha256"
sha256sum -c "$BACKUP_ROOT/checksums.sha256"
echo "$BACKUP_ROOT"
