-- Round 4: nullable audit fields for raw Fusion output and calibration provenance.
-- Run this migration before deploying Backend code that maps these columns.
-- PostgreSQL 15 / TimescaleDB; safe to run repeatedly.

BEGIN;

ALTER TABLE ai_analysis
    ADD COLUMN IF NOT EXISTS fusion_logits_json TEXT,
    ADD COLUMN IF NOT EXISTS fusion_probs_raw_json TEXT,
    ADD COLUMN IF NOT EXISTS fusion_calibration_method VARCHAR(100),
    ADD COLUMN IF NOT EXISTS fusion_calibration_artifact_sha256 VARCHAR(64);

COMMIT;
