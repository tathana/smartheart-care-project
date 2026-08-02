#!/usr/bin/env bash
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MIGRATIONS=(
  20260802_add_fusion_calibration_audit.sql
  20260802_add_safety_gate_audit.sql
  20260802_add_decision_contract_audit.sql
  20260802_add_alert_processing_contract.sql
)

for migration in "${MIGRATIONS[@]}"; do
  echo "Applying $migration"
  docker exec -i smartheart_db_prod psql \
    -v ON_ERROR_STOP=1 \
    -U "${POSTGRES_USER:?}" \
    -d "${POSTGRES_DB:?}" < "$BACKEND_DIR/migrations/$migration"
done

docker exec smartheart_db_prod psql -v ON_ERROR_STOP=1 -U "${POSTGRES_USER:?}" -d "${POSTGRES_DB:?}" -c \
  "SELECT column_name FROM information_schema.columns WHERE table_name IN ('ecg_sessions','session_results','ai_analysis','alerts') ORDER BY table_name, ordinal_position;"

echo "Production migrations PASS"
