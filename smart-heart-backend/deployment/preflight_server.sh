#!/usr/bin/env bash
set -euo pipefail

EXPECTED_COMMIT="${1:?usage: preflight_server.sh <expected-commit>}"
BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPO_DIR="$(cd "$BACKEND_DIR/.." && pwd)"

test "$(git -C "$REPO_DIR" rev-parse HEAD)" = "$EXPECTED_COMMIT"
test -z "$(git -C "$REPO_DIR" status --porcelain)"
test -f "$BACKEND_DIR/.env"
test -f "$REPO_DIR/smartheart-dashboard/dist/index.html"

if docker compose version >/dev/null 2>&1; then
  COMPOSE=(docker compose)
elif docker-compose version >/dev/null 2>&1; then
  COMPOSE=(docker-compose)
else
  echo "Docker Compose is unavailable" >&2
  exit 1
fi

cd "$BACKEND_DIR"
"${COMPOSE[@]}" --env-file .env -f docker-compose.prod.yml config --quiet
"${COMPOSE[@]}" --env-file .env -f docker-compose.prod.yml ps
docker inspect smartheart_db_prod >/dev/null
docker inspect smartheart_api_prod >/dev/null
docker inspect smartheart_nginx >/dev/null

echo "Server preflight PASS for $EXPECTED_COMMIT"
