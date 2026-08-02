BEGIN;

ALTER TABLE ecg_sessions
    ADD COLUMN IF NOT EXISTS status_message TEXT,
    ADD COLUMN IF NOT EXISTS status_updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    ADD COLUMN IF NOT EXISTS processing_started_at TIMESTAMP WITH TIME ZONE,
    ADD COLUMN IF NOT EXISTS processing_finished_at TIMESTAMP WITH TIME ZONE;

ALTER TABLE alerts
    ADD COLUMN IF NOT EXISTS alert_key VARCHAR(255),
    ADD COLUMN IF NOT EXISTS severity VARCHAR(50) NOT NULL DEFAULT 'attention',
    ADD COLUMN IF NOT EXISTS title VARCHAR(255),
    ADD COLUMN IF NOT EXISTS message TEXT,
    ADD COLUMN IF NOT EXISTS status VARCHAR(50) NOT NULL DEFAULT 'open',
    ADD COLUMN IF NOT EXISTS source VARCHAR(100) NOT NULL DEFAULT 'clinical_safety_gate',
    ADD COLUMN IF NOT EXISTS contract_version VARCHAR(100),
    ADD COLUMN IF NOT EXISTS contract_artifact_sha256 VARCHAR(64),
    ADD COLUMN IF NOT EXISTS acknowledged_at TIMESTAMP WITH TIME ZONE,
    ADD COLUMN IF NOT EXISTS acknowledged_by_user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE SET NULL;

UPDATE alerts
SET alert_key = session_id || ':' || COALESCE(alert_type, 'legacy') || ':legacy:' || alert_id,
    title = COALESCE(title, 'Legacy attention record'),
    message = COALESCE(message, 'Review the associated ECG session.'),
    contract_version = COALESCE(contract_version, 'legacy'),
    contract_artifact_sha256 = COALESCE(contract_artifact_sha256, repeat('0', 64))
WHERE alert_key IS NULL OR title IS NULL OR message IS NULL
   OR contract_version IS NULL OR contract_artifact_sha256 IS NULL;

ALTER TABLE alerts
    ALTER COLUMN alert_key SET NOT NULL,
    ALTER COLUMN title SET NOT NULL,
    ALTER COLUMN message SET NOT NULL,
    ALTER COLUMN contract_version SET NOT NULL,
    ALTER COLUMN contract_artifact_sha256 SET NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_alerts_alert_key ON alerts(alert_key);
CREATE INDEX IF NOT EXISTS ix_alerts_user_status_time ON alerts(user_id, status, alert_time DESC);

COMMIT;
