-- Round 8: additive, nullable audit fields for the single-primary decision contract.
-- Run only after the production backup/checksum verification step.
ALTER TABLE session_results
    ADD COLUMN IF NOT EXISTS decision_contract_version VARCHAR(100),
    ADD COLUMN IF NOT EXISTS decision_mode VARCHAR(100),
    ADD COLUMN IF NOT EXISTS decision_artifact_sha256 VARCHAR(64),
    ADD COLUMN IF NOT EXISTS secondary_alerts_json TEXT;
