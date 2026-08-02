#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${SMARTHEART_BASE_URL:-https://smartheart-care.duckdns.org}"
EXPECTED_COMMIT="${1:?usage: smoke_production.sh <expected-commit>}"

curl --fail --silent --show-error "$BASE_URL/" >/dev/null
docker inspect --format='{{.State.Health.Status}}' smartheart_db_prod | grep -Fx healthy
docker inspect --format='{{.State.Health.Status}}' smartheart_api_prod | grep -Fx healthy
docker exec smartheart_api_prod python -c "from services.model_loader_service import ModelLoaderService; print('backend import PASS')"

echo "Smoke PASS for $EXPECTED_COMMIT"
echo "Manual authenticated checks still required: three-role login, existing session, new fixture, signal, beats, analysis, alerts, and permission denial."
