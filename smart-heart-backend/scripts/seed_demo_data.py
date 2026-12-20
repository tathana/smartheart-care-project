"""
Seed the database with 4 REAL demo sessions, one per diagnosis class
(Normal, AF, PVC, PAC), sourced from the same public research datasets
used to train/evaluate the model (MIT-BIH Arrhythmia, MIT-BIH SVDB,
PhysioNet AF Challenge 2017) — see tests/fixtures/ai/fixture_manifest.json
for the exact record/window provenance and expected labels.

This does NOT fabricate any AI output: it saves each real 10s ECG window
through the normal upload path (StorageService.save_ecg_signal) and then
runs the real inference pipeline (InferenceService.process_session) on it,
exactly as a live upload would. Whatever the model predicts is what gets
stored — this script only chooses *which real signal* to feed it.

The exact 1000-sample (10s @ 100Hz) windows are bundled in
scripts/seed_fixtures/{fixture_id}.npy, pre-extracted from the full
records so this script has no dependency on the original research data
drive and can run anywhere (including Render) as long as DATABASE_URL
is set:

    python scripts/seed_demo_data.py

Set RESEARCH_DATA_ROOT to re-slice from the original full records
instead (only useful on a machine that still has that research dataset).
"""
import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.session import SessionLocal
from database.models import Role, User, Device, EcgSession, EcgRawReference
from services.storage_service import StorageService
from services.inference_service import InferenceService
from services.security import get_password_hash

RESEARCH_DATA_ROOT = os.getenv("RESEARCH_DATA_ROOT")  # optional: only needed to re-slice from raw records
BUNDLED_FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "seed_fixtures")
WINDOW_SAMPLES = 1000  # 10s @ 100Hz

# From tests/fixtures/ai/fixture_manifest.json — real labeled windows from
# the same datasets used for model evaluation.
FIXTURES = [
    {
        "fixture_id": "svdb_normal_842_00217600",
        "label": "Normal",
        "folder": "mit-bih-svdb",
        "record_id": "842",
        "start_sample_100hz": 170000,
    },
    {
        "fixture_id": "af2017_af_A07498_00000000",
        "label": "AF",
        "folder": "physionet-af2017",
        "record_id": "A07498",
        "start_sample_100hz": 0,
    },
    {
        "fixture_id": "mitdb_pvc_223_00208800",
        "label": "PVC",
        "folder": "mit-bih-arr",
        "record_id": "223",
        "start_sample_100hz": 58000,
    },
    {
        "fixture_id": "mitdb_pac_232_00244800",
        "label": "PAC",
        "folder": "mit-bih-arr",
        "record_id": "232",
        "start_sample_100hz": 68000,
    },
]

DEMO_USER_ID = "demo_patient_001"
DEMO_DEVICE_ID = "demo_device_001"


def load_window(fixture: dict) -> np.ndarray:
    bundled_path = os.path.join(BUNDLED_FIXTURES_DIR, f"{fixture['fixture_id']}.npy")
    if os.path.exists(bundled_path):
        return np.load(bundled_path).astype(np.float32)

    if not RESEARCH_DATA_ROOT:
        raise FileNotFoundError(
            f"No bundled fixture at {bundled_path} and RESEARCH_DATA_ROOT is not set "
            "to re-slice it from the original research dataset."
        )
    path = os.path.join(RESEARCH_DATA_ROOT, fixture["folder"], f"{fixture['record_id']}.npy")
    full = np.load(path).astype(np.float32)
    start = fixture["start_sample_100hz"]
    end = start + WINDOW_SAMPLES
    if end > len(full):
        start, end = len(full) - WINDOW_SAMPLES, len(full)
    return full[start:end]


def ensure_demo_user(db):
    if not db.query(Role).filter_by(role_id="role_patient").first():
        db.add(Role(role_id="role_patient", role_name="Patient"))

    if not db.query(User).filter_by(user_id=DEMO_USER_ID).first():
        db.add(User(
            user_id=DEMO_USER_ID,
            role_id="role_patient",
            full_name="Demo Patient",
            email="demo.patient@smartheart.example",
            password_hash=get_password_hash(uuid.uuid4().hex),  # random, not meant to be logged in with
            gender="unspecified",
        ))

    if not db.query(Device).filter_by(device_id=DEMO_DEVICE_ID).first():
        db.add(Device(
            device_id=DEMO_DEVICE_ID,
            user_id=DEMO_USER_ID,
            device_serial="DEMO-SERIAL-001",
            model="Movesense (demo)",
        ))
    db.commit()


def seed_one(db, fixture: dict):
    session_id = f"demo_{fixture['label'].lower()}_{uuid.uuid4().hex[:8]}"
    window = load_window(fixture)

    storage_uri, checksum = StorageService.save_ecg_signal(
        session_id=session_id,
        ecg_data=window.tolist(),
        source_sampling_rate=100,
    )

    now = datetime.now(timezone.utc)
    db.add(EcgSession(
        session_id=session_id,
        user_id=DEMO_USER_ID,
        device_id=DEMO_DEVICE_ID,
        start_time=now - timedelta(seconds=10),
        end_time=now,
        signal_quality="Unknown",
        reliability_score=0.95,
        status="uploaded",
        status_message=f"Seeded from {fixture['fixture_id']} (expected: {fixture['label']})",
    ))
    db.add(EcgRawReference(
        raw_reference_id=f"raw_{session_id}",
        session_id=session_id,
        file_path=storage_uri,
        checksum=checksum,
        source_sampling_rate=100,
    ))
    db.commit()

    print(f"[{fixture['label']}] session {session_id} uploaded, running real inference...")
    InferenceService.process_session(db, session_id)
    print(f"[{fixture['label']}] done — expected '{fixture['label']}', check ai_analysis table for the model's actual output")
    return session_id


def main():
    db = SessionLocal()
    try:
        ensure_demo_user(db)
        session_ids = [seed_one(db, f) for f in FIXTURES]
        print("\nSeeded demo sessions:", json.dumps(session_ids, indent=2))
    finally:
        db.close()


if __name__ == "__main__":
    main()
