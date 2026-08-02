-- Round 5: nullable Notebook 17 safety decision/audit fields.
-- Run after a verified backup and before deploying the corresponding Backend.
-- PostgreSQL 15 / TimescaleDB; safe to run repeatedly.

BEGIN;

ALTER TABLE session_results
    ADD COLUMN IF NOT EXISTS safety_gate_version VARCHAR(100),
    ADD COLUMN IF NOT EXISTS safety_decision VARCHAR(20),
    ADD COLUMN IF NOT EXISTS safety_failed_gates_json TEXT,
    ADD COLUMN IF NOT EXISTS safety_warnings_json TEXT,
    ADD COLUMN IF NOT EXISTS safety_audit_json TEXT;

COMMIT;
