-- =========================================================
-- SYSTEM C: SmartHeart Database Schema (PostgreSQL + TimescaleDB)
-- Target: Phase 2 - Backend Core Platform
-- =========================================================

-- 1. ROLE TABLE
CREATE TABLE IF NOT EXISTS roles (
    role_id VARCHAR(50) PRIMARY KEY,
    role_name VARCHAR(100) NOT NULL
);

-- 2. USER TABLE
CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(50) PRIMARY KEY,
    role_id VARCHAR(50) REFERENCES roles(role_id) ON DELETE SET NULL,
    full_name VARCHAR(255),
    email VARCHAR(255) UNIQUE NOT NULL,
    phone VARCHAR(50) UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    gender VARCHAR(20),
    date_of_birth DATE
);

-- 3. ACCESS PERMISSION TABLE
CREATE TABLE IF NOT EXISTS access_permissions (
    permission_id VARCHAR(50) PRIMARY KEY,
    owner_user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
    viewer_user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
    permission_type VARCHAR(50),
    granted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. DEVICE TABLE
CREATE TABLE IF NOT EXISTS devices (
    device_id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE SET NULL,
    device_serial VARCHAR(100) UNIQUE,
    model VARCHAR(100)
);

-- 5. ECG SESSION TABLE
CREATE TABLE IF NOT EXISTS ecg_sessions (
    session_id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
    device_id VARCHAR(50) REFERENCES devices(device_id) ON DELETE SET NULL,
    start_time TIMESTAMP WITH TIME ZONE NOT NULL,
    end_time TIMESTAMP WITH TIME ZONE NOT NULL,
    avg_heart_rate REAL,
    signal_quality VARCHAR(50),
    reliability_score REAL,
    status VARCHAR(50) DEFAULT 'uploaded', -- uploaded, processing, completed, refused, failed
    status_message TEXT,
    status_updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    processing_started_at TIMESTAMP WITH TIME ZONE,
    processing_finished_at TIMESTAMP WITH TIME ZONE
);

-- 6. HEALTH NOTE TABLE
CREATE TABLE IF NOT EXISTS health_notes (
    note_id VARCHAR(50) PRIMARY KEY,
    session_id VARCHAR(50) REFERENCES ecg_sessions(session_id) ON DELETE CASCADE,
    user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
    date DATE,
    symptom VARCHAR(255),
    description TEXT,
    severity VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 7. ALERT TABLE
CREATE TABLE IF NOT EXISTS alerts (
    alert_id VARCHAR(50) PRIMARY KEY,
    user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE CASCADE,
    session_id VARCHAR(50) REFERENCES ecg_sessions(session_id) ON DELETE CASCADE,
    alert_type VARCHAR(100),
    alert_key VARCHAR(255) NOT NULL UNIQUE,
    severity VARCHAR(50) NOT NULL DEFAULT 'attention',
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'open',
    source VARCHAR(100) NOT NULL DEFAULT 'clinical_safety_gate',
    contract_version VARCHAR(100) NOT NULL,
    contract_artifact_sha256 VARCHAR(64) NOT NULL,
    alert_time TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    acknowledged_at TIMESTAMP WITH TIME ZONE,
    acknowledged_by_user_id VARCHAR(50) REFERENCES users(user_id) ON DELETE SET NULL
);

-- 8. ECG RAW REFERENCE TABLE (File Storage Metadata)
CREATE TABLE IF NOT EXISTS ecg_raw_references (
    raw_reference_id VARCHAR(50) PRIMARY KEY,
    session_id VARCHAR(50) UNIQUE REFERENCES ecg_sessions(session_id) ON DELETE CASCADE,
    file_path VARCHAR(500) NOT NULL, -- storage_uri
    checksum VARCHAR(255),
    source_sampling_rate INTEGER NOT NULL -- e.g., 125, 250
);

-- 9. SESSION RESULT TABLE (Session-level AI Summary)
CREATE TABLE IF NOT EXISTS session_results (
    result_id VARCHAR(50) PRIMARY KEY,
    session_id VARCHAR(50) UNIQUE REFERENCES ecg_sessions(session_id) ON DELETE CASCADE,
    final_label VARCHAR(50),
    final_confidence REAL,
    consistency_score REAL,
    uncertainty_score REAL,
    recommendation TEXT,
    risk_level VARCHAR(50),
    report_summary TEXT,
    safety_gate_version VARCHAR(100),
    safety_decision VARCHAR(20),
    safety_failed_gates_json TEXT,
    safety_warnings_json TEXT,
    safety_audit_json TEXT,
    decision_contract_version VARCHAR(100),
    decision_mode VARCHAR(100),
    decision_artifact_sha256 VARCHAR(64),
    secondary_alerts_json TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 10. ECG WINDOW TABLE
CREATE TABLE IF NOT EXISTS ecg_windows (
    window_id VARCHAR(50) PRIMARY KEY,
    session_id VARCHAR(50) REFERENCES ecg_sessions(session_id) ON DELETE CASCADE,
    window_start TIMESTAMP WITH TIME ZONE NOT NULL,
    window_end TIMESTAMP WITH TIME ZONE NOT NULL
);

-- 11. RR FEATURE TABLE
CREATE TABLE IF NOT EXISTS rr_features (
    feature_id VARCHAR(50) PRIMARY KEY,
    window_id VARCHAR(50) UNIQUE REFERENCES ecg_windows(window_id) ON DELETE CASCADE,
    hr_avg REAL,
    rr_mean REAL,
    rr_std REAL,
    rmssd REAL,
    cv_rr REAL
);

-- 12. WINDOW MORPHOLOGY FEATURE TABLE
CREATE TABLE IF NOT EXISTS window_morphology_features (
    feature_id VARCHAR(50) PRIMARY KEY,
    window_id VARCHAR(50) UNIQUE REFERENCES ecg_windows(window_id) ON DELETE CASCADE,
    p_abn_max REAL,
    p_abn_mean REAL,
    morphology_stability REAL,
    beat_count INTEGER,
    abnormal_ratio REAL,
    qrs_ratio REAL
);

-- 13. AI ANALYSIS TABLE (Window-level reasoning)
CREATE TABLE IF NOT EXISTS ai_analysis (
    analysis_id VARCHAR(50) PRIMARY KEY,
    window_id VARCHAR(50) UNIQUE REFERENCES ecg_windows(window_id) ON DELETE CASCADE,
    window_start TIMESTAMP WITH TIME ZONE NOT NULL,
    window_end TIMESTAMP WITH TIME ZONE NOT NULL,
    normal_prob REAL,
    af_prob REAL,
    pac_prob REAL,
    pvc_prob REAL,
    normal_prob_cal REAL,
    af_prob_cal REAL,
    pac_prob_cal REAL,
    pvc_prob_cal REAL,
    fusion_logits_json TEXT,
    fusion_probs_raw_json TEXT,
    fusion_calibration_method VARCHAR(100),
    fusion_calibration_artifact_sha256 VARCHAR(64),
    consistency_score REAL,
    entropy_score REAL,
    confidence_score REAL,
    uncertainty_score REAL,
    model_version VARCHAR(50),
    risk_level VARCHAR(50),
    prediction_label VARCHAR(50),
    reasoning_message TEXT
);

-- 14. ECG BEAT TABLE
CREATE TABLE IF NOT EXISTS ecg_beats (
    beat_id VARCHAR(50) PRIMARY KEY,
    window_id VARCHAR(50) REFERENCES ecg_windows(window_id) ON DELETE CASCADE,
    r_peak_index INTEGER NOT NULL,
    beat_start TIMESTAMP WITH TIME ZONE NOT NULL,
    beat_end TIMESTAMP WITH TIME ZONE NOT NULL,
    beat_quality REAL
);

-- 15. BEAT ANALYSIS TABLE (Beat-level reasoning)
CREATE TABLE IF NOT EXISTS beat_analysis (
    beat_analysis_id VARCHAR(50) PRIMARY KEY,
    beat_id VARCHAR(50) UNIQUE REFERENCES ecg_beats(beat_id) ON DELETE CASCADE,
    p_abnormality REAL,
    t_abnormality REAL,
    qrs_abnormality REAL,
    beat_label VARCHAR(50),
    beat_confidence REAL
);

-- =========================================================
-- OPTIONAL: TIMESCALEDB HYPERTABLE CREATION
-- (Uncomment and run these after ensuring TimescaleDB extension is enabled)
-- =========================================================
-- CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;
-- SELECT create_hypertable('ecg_windows', 'window_start');
-- SELECT create_hypertable('ai_analysis', 'window_start');
-- SELECT create_hypertable('ecg_beats', 'beat_start');

-- =========================================================
-- SEED DATA (Auto-inserted on first Docker startup)
-- These match the hardcoded IDs used in the Flutter mobile app
-- =========================================================

-- Default Role
INSERT INTO roles (role_id, role_name)
VALUES ('role_patient', 'Patient')
ON CONFLICT (role_id) DO NOTHING;

-- Default Test User (ID matches Flutter app hardcode)
INSERT INTO users (user_id, role_id, full_name, email, password_hash, gender)
VALUES (
    '11111111-1111-1111-1111-111111111111',
    'role_patient',
    'SmartHeart Test Patient',
    'patient@smartheart.local',
    '$2b$12$placeholder_not_for_login_xxxxxxxxxxxxxxxxxxxxxxxxxxx',
    'Unknown'
)
ON CONFLICT (user_id) DO NOTHING;

-- Default Test Device (ID matches Flutter app hardcode)
INSERT INTO devices (device_id, user_id, device_serial, model)
VALUES (
    '22222222-2222-2222-2222-222222222222',
    '11111111-1111-1111-1111-111111111111',
    'MOVESENSE-MEDICAL-001',
    'Movesense Medical'
)
ON CONFLICT (device_id) DO NOTHING;
